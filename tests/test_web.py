import io
import re
import unittest

from pypdf import PdfReader

from tests.apoyo import EntornoPrueba, entrar, pdf_formato


class TestWeb(unittest.TestCase):
    def setUp(self):
        self.e = EntornoPrueba()

    def tearDown(self):
        self.e.cerrar()

    def test_requiere_sesion(self):
        r = self.e.cliente().get("/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/entrar", r.headers["Location"])

    def test_credenciales_invalidas(self):
        r, _ = entrar(self.e.cliente(), contrasena="mala")
        self.assertEqual(r.status_code, 401)

    def test_post_sin_csrf_rechazado(self):
        c = self.e.cliente()
        entrar(c, usuario="aruiz")
        r = c.post("/sellar", data={"documento": (io.BytesIO(pdf_formato()), "a.pdf")})
        self.assertEqual(r.status_code, 400)

    def test_flujo_sellar_y_descargar(self):
        c = self.e.cliente()
        r, token = entrar(c, usuario="aruiz")
        self.assertEqual(r.status_code, 302)
        r = c.post("/sellar", data={"csrf": token, "documento": (io.BytesIO(pdf_formato(2)), "solicitud.pdf")},
                   content_type="multipart/form-data", follow_redirects=True)
        html = r.get_data(as_text=True)
        self.assertIn("DDT-", html)
        enlace = re.search(r'href="(/descargar/[^"]+)"', html).group(1)
        d = c.get(enlace)
        self.assertEqual(d.status_code, 200)
        self.assertEqual(d.mimetype, "application/pdf")
        self.assertEqual(len(PdfReader(io.BytesIO(d.data)).pages), 3)
        self.assertIn(".pdf", d.headers["Content-Disposition"])

        # vista previa en línea, sin marcar como entregada otra vez ni forzar descarga
        ver = enlace.replace("/descargar/", "/ver/")
        v = c.get(ver)
        self.assertEqual(v.status_code, 200)
        self.assertEqual(v.mimetype, "application/pdf")
        self.assertIn("inline", v.headers["Content-Disposition"])

        # otro usuario no puede descargarlo ni verlo
        otro = self.e.cliente()
        entrar(otro, usuario="mgarcia")
        self.assertEqual(otro.get(enlace).status_code, 404)
        self.assertEqual(otro.get(ver).status_code, 404)

    def test_rechazada_sin_ver_ni_descargar(self):
        c = self.e.cliente()
        _, token = entrar(c, usuario="aruiz")
        c.post("/sellar", data={"csrf": token, "documento": (io.BytesIO(b"hola"), "x.pdf")},
               content_type="multipart/form-data")
        html = c.get("/documentos").get_data(as_text=True)
        self.assertIn("Rechazada", html)
        self.assertNotIn("/ver/", html)
        self.assertNotIn("/descargar/", html)

    def test_rechazo_entre_procesadas_respeta_orden(self):
        c = self.e.cliente()
        _, token = entrar(c, usuario="aruiz")
        for nombre, datos_pdf in (("a.pdf", pdf_formato()), ("malo.pdf", b"hola"), ("b.pdf", pdf_formato())):
            c.post("/sellar", data={"csrf": token, "documento": (io.BytesIO(datos_pdf), nombre)},
                   content_type="multipart/form-data")
        html = c.get("/documentos").get_data(as_text=True)
        orden = [x.strip() for x in re.findall(r'class="archivo">([^<]+)<', html)]
        self.assertEqual(orden, ["b.pdf", "malo.pdf", "a.pdf"])

    def test_paginacion_recientes_primero(self):
        c = self.e.cliente()
        _, token = entrar(c, usuario="aruiz")
        for i in range(23):
            c.post("/sellar", data={"csrf": token, "documento": (io.BytesIO(pdf_formato()), f"s{i:02d}.pdf")},
                   content_type="multipart/form-data")
        p1 = c.get("/documentos").get_data(as_text=True)
        folios1 = re.findall(r"DDT-\d{4}-(\d{6})</td>", p1)
        self.assertEqual(len(folios1), 20)
        self.assertEqual(folios1[0], "000023")          # el más reciente primero
        self.assertEqual(folios1, sorted(folios1, reverse=True))
        self.assertIn("1–20 de 23", p1)
        p2 = c.get("/documentos?pagina=2").get_data(as_text=True)
        folios2 = re.findall(r"DDT-\d{4}-(\d{6})</td>", p2)
        self.assertEqual(folios2, ["000003", "000002", "000001"])
        self.assertIn("21–23 de 23", p2)
        # páginas fuera de rango o inválidas no rompen
        self.assertEqual(c.get("/documentos?pagina=99").status_code, 200)
        self.assertEqual(c.get("/documentos?pagina=abc").status_code, 200)

    def test_rechazo_visible(self):
        c = self.e.cliente()
        _, token = entrar(c, usuario="aruiz")
        r = c.post("/sellar", data={"csrf": token, "documento": (io.BytesIO(b"hola"), "x.pdf")},
                   content_type="multipart/form-data", follow_redirects=True)
        self.assertIn("no es un PDF", r.get_data(as_text=True))

    def test_secciones_del_menu(self):
        c = self.e.cliente()
        entrar(c, usuario="aruiz")
        for ruta, texto in (("/", "Constancia de la DDT"),
                            ("/documentos", "Mis documentos sellados"),
                            ("/formatos", "Formatos de solicitud de servicios tecnológicos"),
                            ("/ayuda", "soporte.ti@profepa.gob.mx")):
            r = c.get(ruta)
            self.assertEqual(r.status_code, 200, ruta)
            self.assertIn(texto, r.get_data(as_text=True), ruta)
        self.assertEqual(self.e.cliente().get("/ayuda").status_code, 302)  # requiere sesión

    def test_constancia_solo_grupo_ddt(self):
        for usuario in ("jperez", "soporte", "dmorales"):
            c = self.e.cliente()
            _, token = entrar(c, usuario=usuario)
            r = c.get("/")
            self.assertEqual(r.status_code, 302, usuario)
            self.assertIn("/formatos", r.headers["Location"])
            self.assertNotIn("Constancia de la DDT", c.get("/formatos").get_data(as_text=True))
            r = c.post("/sellar", data={"csrf": token, "documento": (io.BytesIO(pdf_formato()), "a.pdf")},
                       content_type="multipart/form-data")
            self.assertEqual(r.status_code, 403, usuario)

    def test_nota_de_la_ddt_en_la_cadena(self):
        from pfpa_firma import documento
        c = self.e.cliente()
        _, token = entrar(c, usuario="aruiz")
        r = c.post("/sellar", data={"csrf": token, "nota": "Validado por la DDT: procede la baja.",
                                    "documento": (io.BytesIO(pdf_formato()), "a.pdf")},
                   content_type="multipart/form-data", follow_redirects=True)
        enlace = re.search(r'href="(/descargar/[^"]+)"', r.get_data(as_text=True)).group(1)
        final = c.get(enlace).data
        texto = PdfReader(io.BytesIO(final)).pages[-1].extract_text()
        self.assertIn("Nota de la DDT", texto)
        self.assertIn("procede la baja", texto)
        self.assertIn("Nota en el sello", c.get("/documentos").get_data(as_text=True))
        with self.e.bd.transaccion() as cx:
            op = cx.uno("SELECT * FROM operaciones WHERE nota IS NOT NULL")
        self.assertEqual(op["nota"], "Validado por la DDT: procede la baja.")
        # La nota forma parte de la cadena firmada (versión 1.1)
        from datetime import datetime, timezone
        f = datetime(2026, 1, 1, tzinfo=timezone.utc)
        cadena = documento.construir_cadena(op["folio"], "x", "aruiz", f, "h" * 64, nota=op["nota"])
        sin = documento.construir_cadena(op["folio"], "x", "aruiz", f, "h" * 64)
        self.assertNotEqual(cadena, sin)
        self.assertIn("1.1", cadena)

    def test_observaciones_en_mis_documentos(self):
        c = self.e.cliente()
        _, token = entrar(c, usuario="aruiz")
        c.post("/sellar", data={"csrf": token, "nota": "Alta de VPN <b>urgente</b>",
                                "documento": (io.BytesIO(pdf_formato()), "a.pdf")},
               content_type="multipart/form-data")
        html = c.get("/documentos").get_data(as_text=True)
        self.assertIn("Alta de VPN &lt;b&gt;urgente&lt;/b&gt;", html)  # se muestra escapada

    def test_encabezado_solo_nombre(self):
        c = self.e.cliente()
        entrar(c, usuario="aruiz")
        html = c.get("/").get_data(as_text=True)
        self.assertIn("Ana Ruiz Hernández", html)
        self.assertNotIn("Jefa de Departamento", html)

    def test_salir(self):
        c = self.e.cliente()
        _, token = entrar(c)
        c.post("/salir", data={"csrf": token})
        self.assertEqual(c.get("/").status_code, 302)

    def test_encabezados_seguridad(self):
        r = self.e.cliente().get("/entrar")
        self.assertEqual(r.headers["X-Frame-Options"], "SAMEORIGIN")
        self.assertIn("frame-ancestors 'self'", r.headers["Content-Security-Policy"])
        self.assertIn("default-src 'self'", r.headers["Content-Security-Policy"])


if __name__ == "__main__":
    unittest.main()


class TestWebSolicitudes(unittest.TestCase):
    def setUp(self):
        self.e = EntornoPrueba()

    def tearDown(self):
        self.e.cerrar()

    def test_flujo_completo_por_la_web(self):
        from tests.test_solicitudes import formulario
        j = self.e.cliente()
        _, token = entrar(j)
        self.assertIn("Llenar en línea", j.get("/formatos").get_data(as_text=True))
        self.assertEqual(j.get("/formatos/DDT-FO-004/nuevo").status_code, 200)
        self.assertEqual(j.get("/formatos/../../etc/nuevo").status_code, 404)

        # Sellar con datos incompletos: se guarda como borrador y muestra errores
        r = j.post("/solicitudes/guardar", data={"csrf": token, "codigo": "DDT-FO-004", "accion": "sellar",
                                                 "modalidad": "Retención"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Revise la solicitud", r.get_data(as_text=True))

        datos = dict(formulario(designado_correo="mgarcia@simulado.local"), csrf=token, codigo="DDT-FO-004",
                     accion="sellar", observaciones="para pruebas")
        r = j.post("/solicitudes/guardar", data=datos)
        self.assertEqual(r.status_code, 302)
        detalle = r.headers["Location"]
        html = j.get(detalle).get_data(as_text=True)
        self.assertIn("En validación · 1 de 4", html)
        sid = detalle.rstrip("/").split("/")[-1]
        pdf = j.get(f"/solicitudes/{sid}/descargar").data

        # Un tercero no puede consultarla
        otro = self.e.cliente()
        entrar(otro, usuario="soporte")  # la mesa sí puede
        self.assertEqual(otro.get(f"/solicitudes/{sid}").status_code, 200)

        # Validación del designado: carga, revisión y confirmación
        m = self.e.cliente()
        _, tm = entrar(m, usuario="mgarcia")
        self.assertEqual(m.get(f"/solicitudes/{sid}").status_code, 404)  # aún no participa
        r = m.post("/validar", data={"csrf": tm, "documento": (io.BytesIO(pdf), "s.pdf")},
                   content_type="multipart/form-data")
        self.assertIn("Validar como Designado de resguardo", r.get_data(as_text=True))
        self.assertEqual(m.get(f"/solicitudes/{sid}/ver").status_code, 200)  # puede revisarla
        r = m.post("/validar/confirmar", data={"csrf": tm}, follow_redirects=True)
        self.assertIn("Validación registrada", r.get_data(as_text=True))
        pdf2 = m.get(f"/solicitudes/{sid}/descargar").data

        # Validación de la DDT con el PDF actualizado
        s = self.e.cliente()
        _, ts = entrar(s, usuario="soporte")
        s.post("/validar", data={"csrf": ts, "documento": (io.BytesIO(pdf2), "s.pdf")},
               content_type="multipart/form-data")
        r = s.post("/validar/confirmar", data={"csrf": ts}, follow_redirects=True)
        self.assertIn("Validación registrada", r.get_data(as_text=True))
        pdf3 = s.get(f"/solicitudes/{sid}/descargar").data

        # Acuse de entrega por un mando de la DDT
        a = self.e.cliente()
        _, ta = entrar(a, usuario="aruiz")
        r = a.post("/validar", data={"csrf": ta, "documento": (io.BytesIO(pdf3), "s.pdf")},
                   content_type="multipart/form-data")
        self.assertIn("Acuse de entrega", r.get_data(as_text=True))
        r = a.post("/validar/confirmar", data={"csrf": ta}, follow_redirects=True)
        self.assertIn("Completa", r.get_data(as_text=True))

        # Mis documentos del designado muestra la solicitud que validó
        lista = m.get("/documentos").get_data(as_text=True)
        self.assertIn("DDT-FO-004", lista)
        self.assertIn("usted la validó", lista)
        self.assertNotIn("para pruebas", lista)  # las observaciones son solo del solicitante

    def test_borrador_y_previa(self):
        from tests.test_solicitudes import formulario
        j = self.e.cliente()
        _, token = entrar(j)
        r = j.post("/solicitudes/guardar", data=dict(formulario(), csrf=token, codigo="DDT-FO-004", accion="guardar"))
        editar = r.headers["Location"]
        self.assertIn("/editar", editar)
        sid = editar.split("/")[-2]
        previa = j.get(f"/solicitudes/{sid}/previa")
        self.assertEqual(previa.mimetype, "application/pdf")
        lista = j.get("/documentos").get_data(as_text=True)
        self.assertIn("Borrador", lista)
        otro = self.e.cliente()
        entrar(otro, usuario="mgarcia")
        self.assertEqual(otro.get(editar).status_code, 404)
        self.assertEqual(otro.get(f"/solicitudes/{sid}/previa").status_code, 404)
        j.post(f"/solicitudes/{sid}/eliminar", data={"csrf": token})
        self.assertNotIn('class="estado borrador"', j.get("/documentos").get_data(as_text=True))
