"""Utilidades de prueba: PDFs de ejemplo y aplicación aislada en un directorio temporal."""

import io
import shutil
import tempfile

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from pfpa_firma import create_app
from pfpa_firma.config import Configuracion

CODIGO = "FO-DDT-001"


def pdf_formato(paginas=1, codigo=CODIGO, extra=None):
    salida = io.BytesIO()
    c = canvas.Canvas(salida, pagesize=letter)
    for i in range(paginas):
        if i == 0 and codigo:
            c.drawString(72, 740, f"PROFEPA  Código: {codigo}  Versión: 03")
            c.drawString(72, 720, "SOLICITUD DE SERVICIOS TICS")
        c.drawString(72, 680, f"Hoja {i + 1} de {paginas}")
        c.showPage()
    c.save()
    datos = salida.getvalue()
    if extra:
        datos = extra(datos)
    return datos


def con_javascript(contenido):
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(contenido)))
    w.add_js("app.alert('hola');")
    s = io.BytesIO()
    w.write(s)
    return s.getvalue()


class EntornoPrueba:
    def __init__(self, **cfg):
        self.dir = tempfile.mkdtemp(prefix="pfpa-prueba-")
        valores = dict(
            BASE_DATOS_URL=f"sqlite:///{self.dir}/bd.sqlite",
            DIRECTORIO_DOCUMENTOS=f"{self.dir}/docs",
            FIRMA_LLAVE_PRIVADA=f"{self.dir}/llave.pem",
            FORMATO_CODIGO=CODIGO,
            PAGINAS_MAXIMAS=2,
            ANTIMALWARE_OBLIGATORIO=False,
            CLAMD_HOST="",
        )
        valores.update(cfg)
        self.cfg = Configuracion(**valores)
        self.app = create_app(self.cfg)
        self.app.testing = True
        ctx = self.app.extensions["pfpa"]
        self.bd, self.almacen, self.llave = ctx["bd"], ctx["almacen"], ctx["llave"]

    def cliente(self):
        return self.app.test_client()

    def cerrar(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def entrar(cliente, usuario="jperez", contrasena="prueba"):
    cliente.get("/entrar")
    with cliente.session_transaction() as s:
        token = s["csrf"]
    r = cliente.post("/entrar", data={"usuario": usuario, "contrasena": contrasena, "csrf": token})
    with cliente.session_transaction() as s:
        token = s.get("csrf")
    return r, token
