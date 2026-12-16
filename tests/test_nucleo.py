import io
import threading
import unittest

from pypdf import PdfReader

from pfpa_firma import documento, folio, servicio
from pfpa_firma.datos import sincronizar_usuario, obtener_usuario
from pfpa_firma.identidad import IdentidadInstitucional, normalizar_usuario

from tests.apoyo import EntornoPrueba, con_javascript, pdf_formato


class Base(unittest.TestCase):
    def setUp(self):
        self.e = EntornoPrueba()
        uid = sincronizar_usuario(self.e.bd, IdentidadInstitucional(
            "8f9c1c7e-0000-4000-8000-000000000001", "jperez", "Juan Pérez López", "j@x", "DDT",
            "Jefe de Departamento"))
        self.usuario = obtener_usuario(self.e.bd, uid)

    def tearDown(self):
        self.e.cerrar()

    def procesar(self, contenido, nombre="solicitud.pdf"):
        return servicio.procesar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, self.usuario, nombre, contenido)


class TestFolio(Base):
    def test_consecutivo_y_reinicio_anual(self):
        with self.e.bd.transaccion() as c:
            a = folio.asignar(c, "DDT", 2026)
            b = folio.asignar(c, "DDT", 2026)
            n = folio.asignar(c, "DDT", 2027)
        self.assertEqual((a, b, n), ("DDT-2026-000001", "DDT-2026-000002", "DDT-2027-000001"))

    def test_concurrencia_sin_duplicados(self):
        obtenidos, errores = [], []

        def tomar():
            try:
                for _ in range(10):
                    with self.e.bd.transaccion() as c:
                        obtenidos.append(folio.asignar(c, "DDT", 2026))
            except Exception as ex:  # pragma: no cover
                errores.append(ex)

        hilos = [threading.Thread(target=tomar) for _ in range(8)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        self.assertEqual(errores, [])
        self.assertEqual(len(obtenidos), 80)
        self.assertEqual(len(set(obtenidos)), 80)
        self.assertEqual(max(obtenidos), "DDT-2026-000080")

    def test_namespace_invalido(self):
        with self.assertRaises(ValueError), self.e.bd.transaccion() as c:
            folio.asignar(c, "ddt; DROP", 2026)


class TestProcesamiento(Base):
    def test_flujo_completo(self):
        original = pdf_formato(paginas=2)
        r = self.procesar(original)
        self.assertTrue(r.exitoso, r.motivo)
        self.assertRegex(r.folio, r"^DDT-\d{4}-000001$")

        with self.e.bd.transaccion() as c:
            docs = {d["tipo"]: d for d in c.todos("SELECT * FROM documentos WHERE operacion_id = ?",
                                                    (r.operacion_id,))}
            op = c.uno("SELECT * FROM operaciones WHERE id = ?", (r.operacion_id,))
        # original intacto y con su huella
        self.assertEqual(self.e.almacen.leer(docs["ORIGINAL"]["ruta"]), original)
        self.assertEqual(docs["ORIGINAL"]["sha256"], documento.sha256(original))
        # procesado = hojas originales + 1
        procesado = self.e.almacen.leer(docs["PROCESADO"]["ruta"])
        self.assertEqual(len(PdfReader(io.BytesIO(procesado)).pages), 3)
        self.assertEqual(docs["PROCESADO"]["sha256"], documento.sha256(procesado))
        self.assertNotEqual(docs["PROCESADO"]["sha256"], docs["ORIGINAL"]["sha256"])
        # hojas originales sin cambios de contenido
        texto_orig = [p.extract_text() for p in PdfReader(io.BytesIO(original)).pages]
        texto_proc = [p.extract_text() for p in PdfReader(io.BytesIO(procesado)).pages[:2]]
        self.assertEqual(texto_orig, texto_proc)
        # la hoja muestra firmante, cargo y una Firma Digital verificable sobre la cadena registrada
        hoja = PdfReader(io.BytesIO(procesado)).pages[-1].extract_text()
        for texto in ("SELLOS DIGITALES", "Firmante", "JUAN PÉREZ LÓPEZ", "Sello Digital", r.folio,
                      "solo es válido para solicitudes de servicios tecnológicos"):
            self.assertIn(texto, hoja.replace("\n", " "))
        for ausente in ("Cargo", "Área", "Firma Digital"):
            self.assertNotIn(ausente, hoja)
        [(numero, firma_impresa)] = documento.leer_sellos(procesado, self.e.llave.largo_firma)
        self.assertEqual(numero, r.folio)
        self.assertEqual(firma_impresa, op["firma_digital"])
        self.assertEqual(len(firma_impresa), 344)  # RSA-2048 en Base64
        cadena = op["cadena_digital"]
        self.assertIn(documento.sha256(original), cadena)
        self.assertIn(r.folio, cadena)
        self.assertTrue(self.e.llave.verificar(cadena, firma_impresa))
        self.assertEqual(op["estado"], servicio.PROCESADA)

    def test_firma_detecta_alteracion(self):
        from datetime import datetime, timezone
        cadena = documento.construir_cadena("DDT-2026-000001", "guid", "jperez",
                                            datetime.now(timezone.utc), "a" * 64)
        f = self.e.llave.firmar(cadena)
        self.assertTrue(self.e.llave.verificar(cadena, f))
        self.assertFalse(self.e.llave.verificar(cadena.replace("000001", "000002"), f))
        self.assertFalse(self.e.llave.verificar(cadena, f[:-8] + "AAAAAAA="))
        self.assertFalse(self.e.llave.verificar(cadena, "no-es-base64"))

    def test_rechazos_no_consumen_folio(self):
        casos = {
            b"esto no es pdf": "no es un PDF",
            pdf_formato(paginas=3): "máximo 2",
            pdf_formato(codigo="OTRO-FORMATO"): "formato admitido",
            pdf_formato(extra=con_javascript): "no permitidos",
            b"%PDF-1.7\n basura": "dañado",
            b"": "vacío",
        }
        for contenido, esperado in casos.items():
            r = self.procesar(contenido)
            self.assertEqual(r.estado, servicio.RECHAZADA, esperado)
            self.assertIsNone(r.folio)
            self.assertIn(esperado, r.motivo)
        r = self.procesar(pdf_formato())
        self.assertTrue(r.folio.endswith("-000001"))

    def test_antimalware_obligatorio_sin_clamd_falla_cerrado(self):
        self.e.cfg.ANTIMALWARE_OBLIGATORIO = True
        r = self.procesar(pdf_formato())
        self.assertEqual(r.estado, servicio.FALLIDA)
        self.assertIsNone(r.folio)

    def test_falla_interna_conserva_folio(self):
        original = documento.generar_hoja_sellos
        documento.generar_hoja_sellos = lambda *_: (_ for _ in ()).throw(RuntimeError("x"))
        try:
            r = self.procesar(pdf_formato())
        finally:
            documento.generar_hoja_sellos = original
        self.assertEqual(r.estado, servicio.FALLIDA)
        self.assertTrue(r.folio.endswith("-000001"))
        siguiente = self.procesar(pdf_formato())
        self.assertTrue(siguiente.folio.endswith("-000002"))  # el folio fallido no se reutiliza


class TestSellosAcumulados(Base):
    def setUp(self):
        super().setUp()
        self.usuarios = [self.usuario]
        for i, (u, n) in enumerate((("mgarcia", "María García Ruiz"), ("lsoto", "Luis Soto"),
                                    ("arios", "Ana Ríos"), ("pvega", "Pedro Vega"), ("cruiz", "Carla Ruiz")), 2):
            uid = sincronizar_usuario(self.e.bd, IdentidadInstitucional(
                f"8f9c1c7e-0000-4000-8000-00000000000{i}", u, n, "", "Área", "Cargo"))
            self.usuarios.append(obtener_usuario(self.e.bd, uid))

    def sellar_como(self, usuario, contenido):
        return servicio.procesar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, usuario, "s.pdf", contenido)

    def procesado(self, r):
        with self.e.bd.transaccion() as c:
            ruta = c.uno("SELECT ruta FROM documentos WHERE operacion_id = ? AND tipo = 'PROCESADO'",
                         (r.operacion_id,))["ruta"]
        return self.e.almacen.leer(ruta)

    def test_segundo_sello_se_acumula(self):
        import os
        from scripts.verificar import verificar
        original = pdf_formato(paginas=2)
        r1 = self.sellar_como(self.usuarios[0], original)
        r2 = self.sellar_como(self.usuarios[1], self.procesado(r1))
        self.assertTrue(r2.exitoso, r2.motivo)
        final = self.procesado(r2)
        lector = PdfReader(io.BytesIO(final))
        self.assertEqual(len(lector.pages), 4)  # 2 hojas del formato + 1 hoja de sellos por firmante
        texto_formato = [p.extract_text() for p in PdfReader(io.BytesIO(original)).pages]
        self.assertEqual([p.extract_text() for p in lector.pages[:2]], texto_formato)
        self.assertIn("JUAN PÉREZ LÓPEZ", lector.pages[2].extract_text())
        self.assertIn("MARÍA GARCÍA RUIZ", lector.pages[3].extract_text())
        sellos = documento.leer_sellos(final, self.e.llave.largo_firma)
        self.assertEqual([f for f, _ in sellos], [r1.folio, r2.folio])
        # el segundo sello firma sobre la huella del PDF que ya traía el primero
        with self.e.bd.transaccion() as c:
            op2 = c.uno("SELECT * FROM operaciones WHERE id = ?", (r2.operacion_id,))
        self.assertIn(documento.sha256(self.procesado(r1)), op2["cadena_digital"])
        self.assertEqual(op2["numero_sello"], 2)
        archivo = os.path.join(self.e.dir, "final.pdf")
        with open(archivo, "wb") as f:
            f.write(final)
        registro, firmas_ok, informe = verificar(archivo, self.e.cfg, self.e.llave)
        self.assertTrue(registro and firmas_ok, informe)
        self.assertIn("SELLO 2: VÁLIDO", informe)

    def test_mismo_usuario_no_sella_dos_veces(self):
        r1 = self.sellar_como(self.usuarios[0], pdf_formato())
        r2 = self.sellar_como(self.usuarios[0], self.procesado(r1))
        self.assertEqual(r2.estado, servicio.RECHAZADA)
        self.assertIn("ya selló", r2.motivo)
        self.assertIsNone(r2.folio)

    def test_hoja_de_sellos_falsa_se_rechaza(self):
        # Alguien arma en Word una hoja de sellos con el nombre de otro y la pega al formato
        falsa = documento.generar_hoja_sellos("x", {
            "folio": "DDT-2026-000999", "nombre": "Jefe Inventado", "cargo": "Director", "area": "x",
            "fecha_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc),
            "firma": "A" * 344,
        })
        r = self.sellar_como(self.usuarios[1], documento.ensamblar(pdf_formato(), falsa, "x"))
        self.assertEqual(r.estado, servicio.RECHAZADA)
        self.assertIsNone(r.folio)

    def test_sellado_modificado_se_rechaza(self):
        r1 = self.sellar_como(self.usuarios[0], pdf_formato())
        alterado = self.procesado(r1) + b"\n% modificado\n"
        r2 = self.sellar_como(self.usuarios[1], alterado)
        self.assertEqual(r2.estado, servicio.RECHAZADA)
        self.assertIn("modificado después de sellarse", r2.motivo)

    def test_maximo_de_sellos(self):
        r = self.sellar_como(self.usuarios[0], pdf_formato())
        for u in self.usuarios[1:5]:
            r = self.sellar_como(u, self.procesado(r))
            self.assertTrue(r.exitoso, r.motivo)
        sellos = documento.leer_sellos(self.procesado(r), self.e.llave.largo_firma)
        self.assertEqual(len(sellos), 5)
        r6 = self.sellar_como(self.usuarios[5], self.procesado(r))
        self.assertEqual(r6.estado, servicio.RECHAZADA)
        self.assertIn("máximo de 5", r6.motivo)


class TestIdentidad(unittest.TestCase):
    def test_normalizar_usuario(self):
        for entrada in ("jperez", "PROFEPA\\jperez", "jperez@profepa.gob.mx", "  jperez "):
            self.assertEqual(normalizar_usuario(entrada), "jperez")


if __name__ == "__main__":
    unittest.main()


class TestVerificacion(Base):
    def test_script_verificar(self):
        import os
        from scripts.verificar import verificar
        r = self.procesar(pdf_formato())
        with self.e.bd.transaccion() as c:
            ruta = c.uno("SELECT ruta FROM documentos WHERE operacion_id = ? AND tipo = 'PROCESADO'",
                         (r.operacion_id,))["ruta"]
        procesado = self.e.almacen.leer(ruta)
        archivo = os.path.join(self.e.dir, "recibido.pdf")
        with open(archivo, "wb") as f:
            f.write(procesado)
        registro, firma_ok, _ = verificar(archivo, self.e.cfg, self.e.llave)
        self.assertTrue(registro and firma_ok)

        # Hoja falsa: mismo diseño y folio real, pero firma inventada
        hoja_falsa = documento.generar_hoja_sellos("x", {
            "folio": r.folio, "nombre": "Otro", "cargo": "x", "area": "x",
            "fecha_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc),
            "firma": self.e.llave.firmar("cadena inventada"),
        })
        falso = documento.ensamblar(pdf_formato(), hoja_falsa, r.folio)
        with open(archivo, "wb") as f:
            f.write(falso)
        registro, firma_ok, informe = verificar(archivo, self.e.cfg, self.e.llave)
        self.assertFalse(registro)
        self.assertFalse(firma_ok, informe)
