"""Validación del PDF recibido, cadena digital y hoja de SELLOS DIGITALES.

Conceptos (no confundir con firma electrónica avanzada ni PAdES):

- Huella: SHA-256 de los bytes del PDF original recibido.
- Cadena digital: texto que une folio, identidad autenticada, fecha y huella.
- Firma Digital: firma RSA del servidor sobre la cadena (ver firma.py). Una hoja
  copiada o editada a mano no puede producir una firma válida.

El hash del PDF procesado no puede imprimirse dentro de él mismo (cambiaría al
imprimirlo); se calcula después y se conserva en la base de datos.
"""

import hashlib
import io
import re
from datetime import timezone
from zoneinfo import ZoneInfo

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

VERSION_CADENA = "1.0"
VERSION_CADENA_NOTA = "1.1"   # agrega la huella SHA-256 de la nota de la DDT
ZONA_MEXICO = ZoneInfo("America/Mexico_City")
LEYENDA_VALIDEZ = ("Este sello digital solo es válido para solicitudes de servicios tecnológicos "
                   "dirigidas a la Dirección de Desarrollo Tecnológico de la PROFEPA.")
LEYENDA = "El presente formato solo es válido con los sellos digitales correspondientes."
ACLARACION = (
    "Los sellos digitales acreditan que el documento fue presentado en PFPA-FIRMA por el usuario "
    "institucional autenticado mediante el Directorio Activo, en la fecha y hora indicadas. El sello digital "
    "es emitido por el sistema sobre la huella SHA-256 del documento recibido y los datos de la operación. "
    "No constituye firma electrónica."
)


class DocumentoRechazado(Exception):
    """El documento no cumple las condiciones para procesarse. El mensaje es apto para el usuario."""


def sha256(contenido):
    return hashlib.sha256(contenido).hexdigest()


# ------------------------------------------------------------------ validación

def validar_basico(contenido, tamano_maximo_bytes):
    """Controles que no requieren interpretar el PDF (antes del antimalware)."""
    if not contenido:
        raise DocumentoRechazado("El archivo está vacío.")
    if len(contenido) > tamano_maximo_bytes:
        raise DocumentoRechazado(
            f"El archivo excede el tamaño máximo permitido ({tamano_maximo_bytes // (1024 * 1024)} MB)."
        )
    if not contenido[:1024].lstrip().startswith(b"%PDF-"):
        raise DocumentoRechazado("El archivo no es un PDF.")


def validar_estructura(contenido, paginas_maximas, codigo_formato=""):
    """Controles que interpretan el PDF. Devuelve el número de páginas."""
    try:
        lector = PdfReader(io.BytesIO(contenido), strict=False)
        if lector.is_encrypted:
            raise DocumentoRechazado("El PDF está protegido con contraseña o cifrado.")
        paginas = len(lector.pages)
    except DocumentoRechazado:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError, OSError) as e:
        raise DocumentoRechazado("El PDF está dañado o no se pudo leer.") from e

    if paginas < 1:
        raise DocumentoRechazado("El PDF no contiene páginas.")
    if paginas > paginas_maximas:
        raise DocumentoRechazado(
            f"El formato admite como máximo {paginas_maximas} hoja(s); el archivo tiene {paginas}."
        )

    activo = _contenido_activo(lector)
    if activo:
        raise DocumentoRechazado(f"El PDF contiene elementos no permitidos ({activo}).")

    if codigo_formato:
        try:
            texto = lector.pages[0].extract_text() or ""
        except Exception as e:  # la extracción de texto de pypdf puede fallar de muchas formas
            raise DocumentoRechazado("No fue posible leer el texto de la primera hoja.") from e
        if _normalizar(codigo_formato) not in _normalizar(texto):
            raise DocumentoRechazado(
                "El documento no corresponde al formato admitido. Verifique que sea el formato "
                "vigente, generado desde Word como PDF (no escaneado)."
            )
    return paginas


def _normalizar(texto):
    return re.sub(r"\s+", "", texto).upper()


def _contenido_activo(lector):
    """Detecta JavaScript, acciones automáticas, archivos incrustados y lanzadores."""
    raiz = lector.trailer["/Root"]
    if "/OpenAction" in raiz or "/AA" in raiz:
        return "acciones automáticas"
    nombres = raiz.get("/Names")
    if nombres is not None:
        nombres = nombres.get_object()
        if "/JavaScript" in nombres:
            return "JavaScript"
        if "/EmbeddedFiles" in nombres:
            return "archivos incrustados"
    for pagina in lector.pages:
        if "/AA" in pagina:
            return "acciones automáticas"
        for anotacion in pagina.get("/Annots") or []:
            anotacion = anotacion.get_object()
            accion = anotacion.get("/A")
            if accion is not None:
                tipo = accion.get_object().get("/S")
                if tipo in ("/JavaScript", "/Launch", "/SubmitForm", "/ImportData"):
                    return "acciones en anotaciones"
            if anotacion.get("/Subtype") == "/FileAttachment":
                return "archivos adjuntos"
    return None


# ------------------------------------------------------------ cadena digital

def construir_cadena(folio, id_externo, usuario, fecha_utc, hash_original, nota=None):
    """La cadena no lleva espacios para poder leerse de vuelta del PDF sin ambigüedad.

    El nombre visible no forma parte de la cadena: la identidad queda fijada por el
    identificador estable del DA (objectGUID) y el usuario institucional.
    """
    campos = [
        VERSION_CADENA_NOTA if nota else VERSION_CADENA,
        folio,
        _limpiar_campo(id_externo),
        _limpiar_campo(usuario),
        fecha_utc.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        hash_original,
    ]
    if nota:
        # La nota impresa queda firmada: cualquier cambio en su texto invalida el sello.
        campos.append(sha256(nota.encode("utf-8")))
    return "||" + "|".join(campos) + "||"


def _limpiar_campo(valor):
    return re.sub(r"\s+", "", (valor or "").replace("|", "/"))


# ----------------------------------------------------- hoja de SELLOS DIGITALES

def generar_hoja_sellos(formato, sello):
    """Genera una hoja de SELLOS DIGITALES para un sello. Con varios firmantes, cada uno
    agrega su propia hoja al final del documento.

    `sello`: dict con folio, fecha_utc, nombre y firma (el valor criptográfico del sello);
    opcional `validacion` (p. ej. "2 · Designado de resguardo") para solicitudes en línea.
    """
    salida = io.BytesIO()
    doc = SimpleDocTemplate(
        salida, pagesize=letter,
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        title=f"SELLOS DIGITALES {sello['folio']}", author="PFPA-FIRMA",
    )
    titulo = ParagraphStyle("titulo", fontName="Helvetica-Bold", fontSize=14, alignment=1, spaceAfter=2)
    subtitulo = ParagraphStyle("sub", fontName="Helvetica", fontSize=8.5, alignment=1, textColor=colors.grey)
    etiqueta = ParagraphStyle("et", fontName="Helvetica-Bold", fontSize=9, leading=12, spaceBefore=8)
    valor = ParagraphStyle("va", fontName="Helvetica", fontSize=9, leading=12, leftIndent=6)
    firma_estilo = ParagraphStyle("fi", fontName="Helvetica", fontSize=8, leading=10.5, leftIndent=6,
                                  wordWrap="CJK")
    leyenda = ParagraphStyle("le", fontName="Helvetica-Bold", fontSize=9, alignment=1)
    validez = ParagraphStyle("vz", fontName="Helvetica-Oblique", fontSize=8.5, leading=11, alignment=1,
                             textColor=colors.HexColor("#691c32"))
    nota = ParagraphStyle("no", fontName="Helvetica", fontSize=7, leading=9, textColor=colors.grey)

    fecha_local = sello["fecha_utc"].astimezone(ZONA_MEXICO)
    campos = [("Folio", sello["folio"], valor)]
    if sello.get("validacion"):
        campos.append(("Validación", sello["validacion"], valor))
    campos += [
        ("Fecha y hora del sello", f"{fecha_local:%d/%m/%Y %H:%M:%S} (hora del centro de México)", valor),
        ("Firmante", sello["nombre"].upper(), valor),
    ]
    if sello.get("nota"):
        campos.append(("Nota de la DDT", sello["nota"], valor))
    campos += [
        ("Sello Digital", sello["firma"], firma_estilo),
    ]
    bloque = []
    for nombre_campo, contenido, estilo in campos:
        bloque.append(Paragraph(nombre_campo, etiqueta))
        bloque.append(Paragraph(_esc(contenido), estilo))

    marco = Table([[bloque]], colWidths=[17.6 * cm])
    marco.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f2f2f2")),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))

    doc.build([
        Paragraph("SELLOS DIGITALES", titulo),
        Paragraph(f"{_esc(formato)} · PFPA-FIRMA · Dirección de Desarrollo Tecnológico", subtitulo),
        Spacer(1, 16),
        marco,
        Spacer(1, 8),
        Paragraph(LEYENDA_VALIDEZ, validez),
        Spacer(1, 12),
        Paragraph(LEYENDA, leyenda),
        Spacer(1, 10),
        Paragraph(ACLARACION, nota),
    ])
    hoja = salida.getvalue()
    if len(PdfReader(io.BytesIO(hoja)).pages) != 1:
        raise RuntimeError("La hoja de SELLOS DIGITALES no cabe en una sola página.")
    return hoja


def _esc(texto):
    return (str(texto).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def ensamblar(base, hoja_sellos, folio):
    """Conserva todas las hojas de `base` (el formato, y sus hojas de sellos si ya estaba
    sellado) y agrega al final la nueva hoja de sellos."""
    escritor = PdfWriter()
    escritor.append(PdfReader(io.BytesIO(base), strict=False))
    escritor.append(PdfReader(io.BytesIO(hoja_sellos)))
    escritor.add_metadata({"/PFPA_Folio": folio, "/Producer": "PFPA-FIRMA"})
    salida = io.BytesIO()
    escritor.write(salida)
    return salida.getvalue()


def parece_sellado(contenido):
    """True si la última hoja tiene el aspecto de una hoja de SELLOS DIGITALES de PFPA-FIRMA."""
    try:
        texto = PdfReader(io.BytesIO(contenido), strict=False).pages[-1].extract_text() or ""
    except Exception:
        return False
    plano = re.sub(r"\s+", "", texto).upper()
    return "SELLOSDIGITALES" in plano and "PFPA-FIRMA" in plano


def leer_sellos(contenido, largo_firma):
    """Extrae los pares (folio, Sello Digital) de las hojas de SELLOS DIGITALES, en orden.

    `largo_firma`: caracteres Base64 de una firma con la llave vigente (344 para RSA-2048).
    """
    lector = PdfReader(io.BytesIO(contenido), strict=False)
    plano = ""
    for pagina in lector.pages:
        texto = re.sub(r"\s+", "", pagina.extract_text() or "")
        if "SELLOSDIGITALES" in texto.upper():
            plano += texto
    folios = re.findall(r"Folio([A-Z]{2,10}-\d{4}-\d{6})", plano)
    # "Firma Digital" era la etiqueta de las versiones 0.2 a 0.4; se sigue leyendo.
    firmas = re.findall(r"(?:SelloDigital|FirmaDigital)([A-Za-z0-9+/=]{%d})" % largo_firma, plano)
    return list(zip(folios, firmas))
