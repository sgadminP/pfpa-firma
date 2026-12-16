"""PDF de un formato capturado en línea: mismo encabezado y estructura que el formato oficial.

Las firmas autógrafas del formato se sustituyen por la sección "Validaciones", que remite a
las hojas de SELLOS DIGITALES que se agregan al final con cada validación.
"""

import io
from importlib import resources

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import motor_formatos as mf

VERDE = colors.HexColor("#235b4e")
VERDE_CLARO = colors.HexColor("#e6eeeb")
GRIS = colors.HexColor("#6f7271")
BORDE = colors.HexColor("#9a9a9a")
ANCHO = letter[0] - 3.6 * cm
ALTO_ENCABEZADO = 3.1 * cm


def _esc(texto):
    return str(texto).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")


E_TITULO = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=13, leading=16, alignment=1, spaceAfter=8)
E_SECCION = ParagraphStyle("s", fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=colors.white)
E_CELDA = ParagraphStyle("c", fontName="Helvetica", fontSize=8.5, leading=11)
E_NOTA = ParagraphStyle("n", fontName="Helvetica-Oblique", fontSize=8, leading=10, textColor=GRIS)
E_NA = ParagraphStyle("na", fontName="Helvetica-Oblique", fontSize=8.5, leading=11, textColor=GRIS)
E_SUBT = ParagraphStyle("st", fontName="Helvetica-Bold", fontSize=9.5, leading=12, spaceBefore=4, spaceAfter=3)
E_PUNTO = ParagraphStyle("p", fontName="Helvetica", fontSize=8.3, leading=10.8, leftIndent=8, spaceAfter=2)
E_ENC = ParagraphStyle("e", fontName="Helvetica", fontSize=8, leading=10, alignment=1)
E_ENC_B = ParagraphStyle("eb", fontName="Helvetica-Bold", fontSize=8, leading=10, alignment=1)


def _celda(campo, valor, visible):
    etiqueta = f"<b>{_esc(campo['etiqueta'])}:</b> "
    if not visible:
        return Paragraph(etiqueta + "<i>No aplica</i>", E_CELDA)
    texto = mf.valor_legible(campo, valor)
    return Paragraph(etiqueta + (_esc(texto) if texto else "—"), E_CELDA)


def _tabla_seccion(defn, seccion, datos):
    filas, estilos = [[Paragraph(_esc(seccion["titulo"]), E_SECCION), ""]], [("SPAN", (0, 0), (1, 0))]
    if not mf.seccion_visible(seccion, datos):
        filas.append([Paragraph("No aplica para la modalidad seleccionada.", E_NA), ""])
        estilos.append(("SPAN", (0, 1), (1, 1)))
    else:
        if seccion.get("nota"):
            filas.append([Paragraph(_esc(seccion["nota"]), E_NOTA), ""])
            estilos.append(("SPAN", (0, len(filas) - 1), (1, len(filas) - 1)))
        pendiente = None
        for campo in seccion["campos"]:
            if campo["tipo"] == "tabla":
                if pendiente is not None:
                    filas.append([pendiente, ""])
                    pendiente = None
                filas.append([_tabla_renglones(campo, datos.get(campo["id"]) or []), ""])
                estilos += [("SPAN", (0, len(filas) - 1), (1, len(filas) - 1)),
                            ("LEFTPADDING", (0, len(filas) - 1), (-1, len(filas) - 1), 0),
                            ("RIGHTPADDING", (0, len(filas) - 1), (-1, len(filas) - 1), 0),
                            ("TOPPADDING", (0, len(filas) - 1), (-1, len(filas) - 1), 0),
                            ("BOTTOMPADDING", (0, len(filas) - 1), (-1, len(filas) - 1), 0)]
                continue
            celda = _celda(campo, datos.get(campo["id"]), mf.campo_visible(seccion, campo, datos))
            if campo.get("ancho") == 2:
                if pendiente is not None:
                    filas.append([pendiente, ""])
                    pendiente = None
                filas.append([celda, ""])
                estilos.append(("SPAN", (0, len(filas) - 1), (1, len(filas) - 1)))
            elif pendiente is None:
                pendiente = celda
            else:
                filas.append([pendiente, celda])
                pendiente = None
        if pendiente is not None:
            filas.append([pendiente, ""])
    tabla = Table(filas, colWidths=[ANCHO / 2, ANCHO / 2])
    tabla.setStyle(TableStyle(estilos + [
        ("BACKGROUND", (0, 0), (-1, 0), VERDE),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDE),
        ("INNERGRID", (0, 1), (-1, -1), 0.4, BORDE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tabla


def _tabla_renglones(campo, renglones):
    cols = campo["columnas"]
    filas = [[Paragraph(f"<b>{_esc(c['etiqueta'])}</b>", E_CELDA) for c in cols]]
    for r in renglones:
        filas.append([Paragraph(_esc(r.get(c["id"]) or "—"), E_CELDA) for c in cols])
    if not renglones:
        filas.append([Paragraph("Sin renglones capturados.", E_NA)] + [""] * (len(cols) - 1))
    anchos = [ANCHO * c.get("proporcion", 1 / len(cols)) for c in cols]
    t = Table(filas, colWidths=anchos)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), VERDE_CLARO), ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def _bloque_texto(bloque):
    contenido = [Paragraph(_esc(bloque["titulo"]), E_SECCION)]
    cuerpo = [Paragraph(_esc(p), E_PUNTO) for p in bloque["parrafos"]]
    tabla = Table([[contenido], [cuerpo]], colWidths=[ANCHO])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), VERDE), ("BOX", (0, 0), (-1, -1), 0.6, BORDE),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tabla


def _tabla_validaciones(defn, datos):
    """Ruta de sellos: orden, rol, carácter y quién sella. Sustituye las firmas autógrafas."""
    requeridas = mf.validaciones_requeridas(defn, datos)
    filas = [[Paragraph("Ruta de sellos digitales (sustituyen las firmas autógrafas)", E_SECCION), "", ""],
             [Paragraph("<b>Sello</b>", E_CELDA), Paragraph("<b>Quién lo da</b>", E_CELDA),
              Paragraph("<b>Declaración</b>", E_CELDA)]]
    for n, v in enumerate(requeridas, start=1):
        caracter = f" · {_esc(v['caracter'])}" if v.get("caracter") else ""
        filas.append([
            Paragraph(f"<b>{n}. {_esc(v['etiqueta'])}</b>{caracter}", E_CELDA),
            Paragraph(_esc(mf.quien_valida(v, datos)), E_CELDA),
            Paragraph(_esc(v.get("declaracion_pdf") or v["declaracion"]), E_NOTA),
        ])
    no_aplican = [v["etiqueta"] for v in defn["validaciones"] if v not in requeridas]
    if no_aplican:
        filas.append([Paragraph("No aplican en esta solicitud: " + _esc(", ".join(no_aplican)) + ".", E_NA), "", ""])
    filas.append([Paragraph("Cada sello consta en una hoja de SELLOS DIGITALES anexa, con el mismo folio.", E_NA), "", ""])
    tabla = Table(filas, colWidths=[ANCHO * 0.3, ANCHO * 0.27, ANCHO * 0.43])
    estilos = [
        ("SPAN", (0, 0), (-1, 0)), ("BACKGROUND", (0, 0), (-1, 0), VERDE), ("BACKGROUND", (0, 1), (-1, 1), VERDE_CLARO),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDE), ("INNERGRID", (0, 1), (-1, -1), 0.4, BORDE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("SPAN", (0, -1), (-1, -1)),
    ]
    if no_aplican:
        estilos.append(("SPAN", (0, -2), (-1, -2)))
    tabla.setStyle(TableStyle(estilos))
    return tabla


class _LienzoNumerado(rl_canvas.Canvas):
    """Canvas que conoce el total de páginas para dibujar 'Página x de y' en el encabezado."""

    def __init__(self, *args, defn=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._paginas = []
        self._defn = defn

    def showPage(self):
        self._paginas.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._paginas)
        for estado in self._paginas:
            self.__dict__.update(estado)
            _dibujar_encabezado(self, self._defn, self._pageNumber, total)
            super().showPage()
        super().save()


def _dibujar_encabezado(c, defn, pagina, total):
    izq, der = 1.8 * cm, letter[0] - 1.8 * cm
    arriba = letter[1] - 1.2 * cm
    ancho = der - izq
    fila1, fila2 = 1.45 * cm, 0.65 * cm
    c.saveState()
    c.setStrokeColor(BORDE)
    c.setLineWidth(0.6)
    c.rect(izq, arriba - fila1 - fila2, ancho, fila1 + fila2)
    c.line(izq, arriba - fila1, der, arriba - fila1)
    col_logo = 4.2 * cm
    c.line(izq + col_logo, arriba, izq + col_logo, arriba - fila1)
    try:
        logo = ImageReader(io.BytesIO(
            resources.files("pfpa_firma").joinpath("static/img/logo-profepa-color.png").read_bytes()))
        lw, lh = logo.getSize()
        alto = fila1 - 0.3 * cm
        c.drawImage(logo, izq + (col_logo - alto * lw / lh) / 2, arriba - fila1 + 0.15 * cm,
                    width=alto * lw / lh, height=alto, mask="auto")
    except Exception:
        pass
    y = arriba - 0.45 * cm
    for i, linea in enumerate(defn["encabezado"]):
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 8.5 if i == 0 else 8)
        c.drawCentredString(izq + col_logo + (ancho - col_logo) / 2, y, linea)
        y -= 0.38 * cm
    # segunda fila: código y título | versión | fecha de emisión | página
    cols = [ancho * 0.52, ancho * 0.13, ancho * 0.2, ancho * 0.15]
    textos = [f"{defn['codigo']} - {defn['titulo']}", f"Versión {defn['version']}",
              f"Fecha de emisión {defn['fecha_emision']}", f"Página {pagina} de {total}"]
    x = izq
    for i, (w, t) in enumerate(zip(cols, textos)):
        if i:
            c.line(x, arriba - fila1, x, arriba - fila1 - fila2)
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 7.3)
        c.drawCentredString(x + w / 2, arriba - fila1 - fila2 / 2 - 2.5, t)
        x += w
    c.restoreState()


def generar(defn, datos, folio):
    """PDF del formato lleno (sin hojas de sellos). `datos` ya normalizados y con la fecha del sellado."""
    salida = io.BytesIO()
    doc = SimpleDocTemplate(
        salida, pagesize=letter, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
        topMargin=1.2 * cm + ALTO_ENCABEZADO - 0.9 * cm, bottomMargin=1.6 * cm,
        title=f"{defn['codigo']} {folio}", author="PFPA-FIRMA",
    )
    campo_fecha = mf.campo_fecha(defn) or {"id": "", "etiqueta": "Fecha"}
    fecha = mf.valor_legible({"tipo": "fecha"}, datos.get(campo_fecha["id"], ""))
    cabecera = Table([[Paragraph(f"<b>Folio:</b> {_esc(folio)}", E_CELDA),
                       Paragraph(f"<b>{_esc(campo_fecha['etiqueta'])}:</b> {_esc(fecha) or 'se asigna al sellar'}",
                                 E_CELDA)]],
                     colWidths=[ANCHO / 2, ANCHO / 2])
    cabecera.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, BORDE), ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDE),
        ("BACKGROUND", (0, 0), (-1, -1), VERDE_CLARO),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    elementos = [Paragraph(_esc(defn["titulo"]), E_TITULO), cabecera, Spacer(1, 8)]
    for seccion in defn["secciones"]:
        if not seccion.get("titulo"):
            continue
        elementos += [KeepTogether([_tabla_seccion(defn, seccion, datos)]), Spacer(1, 7)]

    que = defn.get("que_sigue")
    if que:
        bloque = [Paragraph(_esc(que["titulo"]), E_SUBT)]
        bloque += [Paragraph(f"<b>{_esc(t)}:</b> {_esc(d)}", E_PUNTO) for t, d in que["puntos"]]
        elementos += [KeepTogether(bloque), Spacer(1, 8)]
    for bloque in defn.get("textos", []):
        elementos += [_bloque_texto(bloque), Spacer(1, 8)]
    elementos.append(KeepTogether([_tabla_validaciones(defn, datos)]))

    doc.build(elementos, canvasmaker=lambda *a, **k: _LienzoNumerado(*a, defn=defn, **k))
    return salida.getvalue()
