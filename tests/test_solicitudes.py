import io
import os
import unittest

from pypdf import PdfReader

from pfpa_firma import documento, solicitudes as sol
from pfpa_firma import motor_formatos as mf
from pfpa_firma.datos import obtener_usuario, sincronizar_usuario
from pfpa_firma.identidad import IdentidadInstitucional

from tests.apoyo import EntornoPrueba

CODIGO = "DDT-FO-004"


def formulario(**extra):
    base = {
        "modalidad": "Retención", "usuario_nombre": "Rosa Martínez Díaz", "usuario_empleado": "12345",
        "usuario_puesto": "Analista", "usuario_adscripcion": "Inspección Industrial", "usuario_movimiento": "Baja",
        "usuario_correo": "rosa@profepa.gob.mx", "usuario_fecha_movimiento": "2026-11-30",
        "activo_equipo": "on", "equipo_descripcion": "Laptop Dell", "equipo_inventario": "INV-1",
        "equipo_ubicacion": "En la DDT", "equipo_acceso": "Sin acceso",
        "motivo": "Información que no puede respaldarse en otro medio", "motivo_justificacion": "Expedientes",
        "designado_nombre": "María García Ruiz", "designado_cargo": "Directora", "designado_empleado": "54321",
        "designado_correo": "MGarcia@simulado.local",
        "solicitante_cargo": "Jefe de Departamento", "solicitante_adscripcion": "DDT",
    }
    base.update(extra)
    return {k: v for k, v in base.items() if v is not None}


class Base(unittest.TestCase):
    def setUp(self):
        self.e = EntornoPrueba()
        self.u = {}
        for usuario, nombre, grupos in (("jperez", "Juan Pérez López", ()), ("mgarcia", "María García Ruiz", ()),
                                        ("soporte", "Mesa de Servicio DDT", ("MESA",)), ("lsoto", "Luis Soto", ()),
                                        ("dmorales", "Diana Morales", ("DRMSG",)), ("rcastro", "Raúl Castro", ()),
                                        ("aruiz", "Ana Ruiz", ("DDT",))):
            uid = sincronizar_usuario(self.e.bd, IdentidadInstitucional(
                f"guid-{usuario}", usuario, nombre, f"{usuario}@simulado.local", grupos=grupos))
            self.u[usuario] = obtener_usuario(self.e.bd, uid)

    def tearDown(self):
        self.e.cerrar()

    def capturar_y_sellar(self, **extra):
        r = sol.guardar_borrador(self.e.bd, self.u["jperez"], CODIGO, formulario(**extra), "nota")
        self.assertTrue(r.valido, (r.errores, r.generales))
        r = sol.sellar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, self.u["jperez"], r.solicitud_id)
        self.assertTrue(r.valido)
        return r.solicitud_id

    def pdf_actual(self, solicitud_id):
        return self.e.almacen.leer(sol.ultima_version(self.e.bd, solicitud_id)["ruta"])

    def validar_como(self, quien, contenido):
        s, version, rol = sol.identificar(self.e.bd, self.u[quien], contenido)
        return sol.validar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, self.u[quien], s["id"],
                           version["version"])


class TestMotor(unittest.TestCase):
    def setUp(self):
        self.d = mf.cargar(CODIGO)
        self.usuario = {"nombre": "Juan", "correo": "j@x.mx"}

    def test_campos_ocultos_se_descartan(self):
        datos = mf.normalizar(self.d, formulario(folio="T-1", liberacion_destino="Baja"), self.usuario)
        self.assertEqual(datos["folio"], "")              # solo Renovación o Liberación
        self.assertEqual(datos["liberacion_destino"], "")  # solo Liberación
        self.assertEqual(datos["solicitante_nombre"], "Juan")  # viene de la sesión, no del formulario

    def test_requeridos_segun_modalidad(self):
        datos = mf.normalizar(self.d, formulario(modalidad="Liberación"), self.usuario)
        errores, _ = mf.validar(self.d, datos)
        self.assertIn("folio", errores)
        self.assertIn("liberacion_destino", errores)
        self.assertNotIn("motivo", errores)

    def test_reglas(self):
        datos = mf.normalizar(self.d, formulario(activo_equipo=None, designado_correo=None), self.usuario)
        errores, generales = mf.validar(self.d, datos)
        self.assertTrue(any("al menos un activo" in g for g in generales))
        self.assertTrue(any("todos sus datos" in g for g in generales))
        self.assertIn("designado_correo", errores)

    def test_opcion_invalida_y_correo(self):
        datos = mf.normalizar(self.d, formulario(modalidad="Hackeo", usuario_correo="no-es-correo"), self.usuario)
        errores, _ = mf.validar(self.d, datos)
        self.assertIn("modalidad", errores)
        self.assertIn("usuario_correo", errores)

    def test_designado_define_validaciones(self):
        con = mf.normalizar(self.d, formulario(), self.usuario)
        sin = mf.normalizar(self.d, formulario(designado_nombre=None, designado_cargo=None,
                                               designado_empleado=None, designado_correo=None), self.usuario)
        self.assertEqual([v["rol"] for v in mf.validaciones_requeridas(self.d, con)], ["SOLICITANTE", "DESIGNADO", "MESA", "ACUSE"])
        self.assertEqual([v["rol"] for v in mf.validaciones_requeridas(self.d, sin)], ["SOLICITANTE", "MESA", "ACUSE"])


class TestFlujo(Base):
    def test_cuatro_sellos_mismo_folio(self):
        sid = self.capturar_y_sellar()
        s = sol.obtener(self.e.bd, sid)
        self.assertEqual(s["estado"], sol.EN_VALIDACION)
        self.assertRegex(s["folio"], r"^DDT-\d{4}-000001$")
        # La mesa recibe y valida hasta que el designado acepta el resguardo
        with self.assertRaises(sol.SolicitudRechazada) as e:
            sol.identificar(self.e.bd, self.u["soporte"], self.pdf_actual(sid))
        self.assertIn("procede después de: Designado de resguardo", str(e.exception))
        self.validar_como("mgarcia", self.pdf_actual(sid))
        self.assertEqual(sol.obtener(self.e.bd, sid)["estado"], sol.EN_VALIDACION)
        with self.assertRaises(sol.SolicitudRechazada):  # el acuse va después de la mesa
            sol.identificar(self.e.bd, self.u["aruiz"], self.pdf_actual(sid))
        self.validar_como("soporte", self.pdf_actual(sid))
        with self.assertRaises(sol.SolicitudRechazada):  # quien recibió no da también el acuse
            sol.identificar(self.e.bd, self.u["soporte"], self.pdf_actual(sid))
        self.validar_como("aruiz", self.pdf_actual(sid))  # mando de la DDT entrega
        s = sol.obtener(self.e.bd, sid)
        self.assertEqual(s["estado"], sol.COMPLETA)

        final = self.pdf_actual(sid)
        lector = PdfReader(io.BytesIO(final))
        base_paginas = PdfReader(io.BytesIO(self.e.almacen.leer(self._version(sid, 0)["ruta"]))).pages
        self.assertEqual(len(lector.pages), len(base_paginas) + 4)
        sellos = documento.leer_sellos(final, self.e.llave.largo_firma)
        self.assertEqual({f for f, _ in sellos}, {s["folio"]})  # mismo folio en los cuatro sellos
        self.assertEqual(len(sellos), 4)
        textos = " ".join(p.extract_text() for p in lector.pages[-4:])
        for t in ("Solicitante", "Designado de resguardo", "Mesa de servicio de la DDT", "Acuse de entrega del equipo"):
            self.assertIn(t, textos)
        # El formato lleva los datos capturados y la fecha de la solicitud
        formato = lector.pages[0].extract_text()
        self.assertIn("Rosa Martínez Díaz", formato)
        self.assertIn(s["folio"], formato)

        from scripts.verificar import verificar
        ruta = os.path.join(self.e.dir, "final.pdf")
        with open(ruta, "wb") as f:
            f.write(final)
        registro, ok, informe = verificar(ruta, self.e.cfg, self.e.llave)
        self.assertTrue(registro and ok, informe)

    def _version(self, sid, n):
        with self.e.bd.transaccion() as c:
            return c.uno("SELECT * FROM solicitud_versiones WHERE solicitud_id = ? AND version = ?", (sid, n))

    def test_sin_designado_mesa_y_acuse(self):
        sid = self.capturar_y_sellar(designado_nombre=None, designado_cargo=None, designado_empleado=None,
                                     designado_correo=None)
        with self.assertRaises(sol.SolicitudRechazada) as e:
            sol.identificar(self.e.bd, self.u["mgarcia"], self.pdf_actual(sid))
        self.assertIn("no corresponde a ninguna validación pendiente", str(e.exception))
        self.validar_como("soporte", self.pdf_actual(sid))
        self.validar_como("aruiz", self.pdf_actual(sid))
        self.assertEqual(sol.obtener(self.e.bd, sid)["estado"], sol.COMPLETA)

    def test_sin_acuse_si_el_equipo_no_esta_en_la_ddt(self):
        sid = self.capturar_y_sellar(equipo_ubicacion="En el área del usuario", designado_nombre=None,
                                     designado_cargo=None, designado_empleado=None, designado_correo=None)
        self.assertEqual(sol.obtener(self.e.bd, sid)["estado"], sol.EN_VALIDACION)
        self.validar_como("soporte", self.pdf_actual(sid))  # solo falta la mesa
        self.assertEqual(sol.obtener(self.e.bd, sid)["estado"], sol.COMPLETA)

    def test_investigacion_no_se_renueva(self):
        defn = mf.cargar(CODIGO)
        datos = mf.normalizar(defn, formulario(modalidad="Renovación", folio="T-1", motivo="Investigación judicial",
                                               oficio="X", autoridad="Y"), self.u["jperez"])
        errores, generales = mf.validar(defn, datos)
        self.assertIn("modalidad", errores)
        self.assertTrue(any("no se renueva" in g for g in generales))

    def test_otro_usuario_no_puede_validar(self):
        sid = self.capturar_y_sellar()
        with self.assertRaises(sol.SolicitudRechazada):
            sol.identificar(self.e.bd, self.u["lsoto"], self.pdf_actual(sid))

    def test_solicitante_no_valida_dos_veces(self):
        sid = self.capturar_y_sellar()
        with self.assertRaises(sol.SolicitudRechazada) as e:
            sol.identificar(self.e.bd, self.u["jperez"], self.pdf_actual(sid))
        self.assertIn("ya validó", str(e.exception))

    def test_version_anterior_se_rechaza(self):
        sid = self.capturar_y_sellar()
        v1 = self.pdf_actual(sid)
        self.validar_como("mgarcia", v1)
        with self.assertRaises(sol.SolicitudRechazada) as e:
            sol.identificar(self.e.bd, self.u["soporte"], v1)
        self.assertIn("versión más reciente", str(e.exception))

    def test_pdf_modificado_se_rechaza(self):
        sid = self.capturar_y_sellar()
        with self.assertRaises(sol.SolicitudRechazada):
            sol.identificar(self.e.bd, self.u["soporte"], self.pdf_actual(sid) + b"\n%x\n")

    def test_borrador_invalido_no_se_sella(self):
        r = sol.guardar_borrador(self.e.bd, self.u["jperez"], CODIGO, {"modalidad": "Retención"})
        self.assertFalse(r.valido)
        r2 = sol.sellar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, self.u["jperez"], r.solicitud_id)
        self.assertFalse(r2.valido)
        s = sol.obtener(self.e.bd, r.solicitud_id)
        self.assertEqual(s["estado"], sol.BORRADOR)
        self.assertIsNone(s["folio"])

    def test_no_se_sella_dos_veces_ni_por_otro(self):
        r = sol.guardar_borrador(self.e.bd, self.u["jperez"], CODIGO, formulario())
        with self.assertRaises(sol.SolicitudRechazada):
            sol.sellar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, self.u["mgarcia"], r.solicitud_id)
        sol.sellar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, self.u["jperez"], r.solicitud_id)
        with self.assertRaises(sol.SolicitudRechazada):
            sol.sellar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, self.u["jperez"], r.solicitud_id)

    def test_constancia_ddt_sobre_pdf_de_solicitud(self):
        from pfpa_firma import servicio
        sid = self.capturar_y_sellar()
        original = self.pdf_actual(sid)
        r = servicio.procesar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, self.u["aruiz"], "x.pdf",
                              original, nota="Se autoriza con prioridad alta.")
        self.assertEqual(r.estado, servicio.PROCESADA, getattr(r, "motivo", None))
        # la constancia no altera la ruta de sellos de la solicitud
        self.assertEqual(sol.obtener(self.e.bd, sid)["estado"], sol.EN_VALIDACION)


FO010 = {
    "u_nombre": "Luis Soto", "u_correo": "lsoto@simulado.local", "u_numemp": "9", "u_puesto": "Inspector", "u_adsc": "Inspección", "u_ext": "1234", "u_oficina": "Piso 3",
    "tipo_oficina": "Oficinas centrales",
    "bienes-0-bien": "Computadora", "bienes-0-marca": "Dell", "bienes-0-serie": "ABC", "bienes-0-inv": "INV-9",
    "motivo": "Comisión", "lugar": "Veracruz", "f_salida": "2026-12-10", "f_retorno": "2026-12-20",
    "s_cargo": "Directora", "s_adsc": "Inspección",
}


class TestOtrosFormatos(Base):
    def sellar_como(self, quien, codigo, form):
        r = sol.guardar_borrador(self.e.bd, self.u[quien], codigo, form)
        self.assertTrue(r.valido, (r.errores, r.generales))
        sol.sellar(self.e.bd, self.e.almacen, self.e.cfg, self.e.llave, self.u[quien], r.solicitud_id)
        return r.solicitud_id

    def _base(self, sid):
        with self.e.bd.transaccion() as c:
            v = c.uno("SELECT ruta FROM solicitud_versiones WHERE solicitud_id = ? AND version = 0", (sid,))
        return self.e.almacen.leer(v["ruta"])

    def roles(self, sid):
        return [v["rol"] for v in sol.validaciones_de(self.e.bd, sid)]

    def test_fo003_termina_con_la_mesa(self):
        sid = self.sellar_como("jperez", "DDT-FO-003", {
            "usu_nombre": "Rosa", "usu_numero": "1", "usu_puesto": "A", "usu_adscripcion": "B",
            "usu_correo": "rosa@profepa.gob.mx", "ori_correo": "on", "alcance": "Total del origen",
            "ubicacion": "Oficinas centrales",
            "medio": "Disco", "motivo": "Baja", "sol_cargo": "Jefe", "sol_adscripcion": "DDT"})
        self.assertEqual(sol.obtener(self.e.bd, sid)["estado"], sol.EN_VALIDACION)
        with self.assertRaises(sol.SolicitudRechazada):  # un mando DDT no es la mesa
            sol.identificar(self.e.bd, self.u["aruiz"], self.pdf_actual(sid))
        self.validar_como("soporte", self.pdf_actual(sid))
        s = sol.obtener(self.e.bd, sid)
        self.assertEqual(s["estado"], sol.COMPLETA)
        self.assertEqual(self.roles(sid), ["SOLICITANTE", "MESA"])
        self.assertTrue(s["datos"]["fecha"])
        texto = PdfReader(io.BytesIO(self._base(sid))).pages[0].extract_text()
        self.assertIn("Fecha de la solicitud:", texto)
        self.assertIn(s["datos"]["fecha"][8:10], texto)

    def test_fo003_usuario_no_solicita_lo_propio(self):
        defn = mf.cargar("DDT-FO-003")
        datos = mf.normalizar(defn, {"usu_correo": "JPEREZ@simulado.local"}, self.u["jperez"])
        _, generales = mf.validar(defn, datos)
        self.assertTrue(any("propia información" in g for g in generales))

    def test_fo010_oficinas_centrales(self):
        # DDT-PR-010: el jefe requisita y autoriza; luego responsiva del usuario; luego DRMSG; luego DDT
        sid = self.sellar_como("mgarcia", "DDT-FO-010", dict(FO010))
        with self.assertRaises(sol.SolicitudRechazada) as e:  # enterado antes de la responsiva
            sol.identificar(self.e.bd, self.u["dmorales"], self.pdf_actual(sid))
        self.assertIn("procede después de: Usuario", str(e.exception))
        self.validar_como("lsoto", self.pdf_actual(sid))
        with self.assertRaises(sol.SolicitudRechazada):  # la DDT va después de Recursos Materiales
            sol.identificar(self.e.bd, self.u["aruiz"], self.pdf_actual(sid))
        self.validar_como("dmorales", self.pdf_actual(sid))
        with self.assertRaises(sol.SolicitudRechazada):  # personal de la mesa: no es jefe de departamento
            sol.identificar(self.e.bd, self.u["soporte"], self.pdf_actual(sid))
        with self.assertRaises(sol.SolicitudRechazada):  # el encargado regional no aplica
            sol.identificar(self.e.bd, self.u["rcastro"], self.pdf_actual(sid))
        self.validar_como("aruiz", self.pdf_actual(sid))
        self.assertEqual(sol.obtener(self.e.bd, sid)["estado"], sol.COMPLETA)
        self.assertEqual(self.roles(sid), ["SOLICITANTE", "USUARIO", "DRMSG", "DDT"])
        texto = " ".join(p.extract_text() for p in PdfReader(io.BytesIO(self.pdf_actual(sid))).pages)
        self.assertIn("Fecha del aviso:", texto)
        self.assertIn("ABC", texto)

    def test_fo010_oficina_regional(self):
        form = dict(FO010, tipo_oficina="Oficina regional", encargado_nombre="Raúl Castro",
                    encargado_correo="rcastro@simulado.local")
        sid = self.sellar_como("mgarcia", "DDT-FO-010", form)
        with self.assertRaises(sol.SolicitudRechazada):  # la DDT no aplica en regionales
            sol.identificar(self.e.bd, self.u["aruiz"], self.pdf_actual(sid))
        self.validar_como("lsoto", self.pdf_actual(sid))
        self.validar_como("rcastro", self.pdf_actual(sid))
        self.assertEqual(sol.obtener(self.e.bd, sid)["estado"], sol.COMPLETA)
        self.assertEqual(self.roles(sid), ["SOLICITANTE", "USUARIO", "ENCARGADO"])

    def test_fo010_reglas(self):
        defn = mf.cargar("DDT-FO-010")
        usuario = self.u["mgarcia"]
        datos = mf.normalizar(defn, dict(FO010, f_retorno="2026-12-01", u_correo="MGARCIA@simulado.local",
                                         **{"bienes-0-serie": ""}), usuario)
        errores, generales = mf.validar(defn, datos)
        self.assertIn("f_retorno", errores)
        self.assertIn("u_correo", errores)
        self.assertIn("bienes", errores)
        sin_bienes = {k: v for k, v in FO010.items() if not k.startswith("bienes")}
        errores, _ = mf.validar(defn, mf.normalizar(defn, sin_bienes, usuario))
        self.assertIn("al menos 1", errores["bienes"])


if __name__ == "__main__":
    unittest.main()
