"""Orquestación de una operación documental.

Flujo: recepción → controles básicos → antimalware → estructura y formato →
huella → folio → cadena y Firma Digital → hoja de SELLOS DIGITALES → PDF procesado →
conservación → PROCESADA. La descarga la marca como ENTREGADA.

El folio se asigna solo cuando el documento ya pasó las validaciones, para no
consumir consecutivos con archivos rechazados. Si una falla interna ocurre
después de asignarlo, la operación queda FALLIDA y el folio no se reutiliza.

Sellos acumulados: si el PDF recibido es idéntico (misma huella SHA-256) a un PDF
sellado por PFPA-FIRMA, se agrega una hoja de sellos más al final, una por firmante.
La cadena del nuevo sello incluye la huella del PDF que ya traía los anteriores.
Un PDF con aspecto de sellado cuya huella no está registrada se rechaza.
"""

import logging
from dataclasses import dataclass

from . import antimalware, datos, documento, folio
from .datos import ahora_utc, iso, iso_preciso, nuevo_id, registrar_evento

log = logging.getLogger(__name__)

RECIBIDA = "RECIBIDA"
RECHAZADA = "RECHAZADA"
PROCESADA = "PROCESADA"
ENTREGADA = "ENTREGADA"
FALLIDA = "FALLIDA"

OBSERVACIONES_MAX = 500


@dataclass
class Resultado:
    operacion_id: str
    estado: str
    folio: str = None
    motivo: str = None

    @property
    def exitoso(self):
        return self.estado == PROCESADA


TITULO_CONSTANCIA = "Constancia de la Dirección de Desarrollo Tecnológico"
NOTA_MAX = 600


def procesar(bd, almacen, cfg, llave, usuario, nombre_archivo, contenido, origen_ip=None, observaciones=None,
             nota=None):
    """Constancia de la DDT sobre un PDF. `nota` se imprime en el sello y queda firmada en la cadena."""
    """`usuario` es la fila de la tabla usuarios del solicitante autenticado."""
    operacion_id = nuevo_id()
    ahora = iso_preciso()
    nombre_archivo = (nombre_archivo or "documento.pdf")[:255]
    observaciones = (observaciones or "").strip()[:OBSERVACIONES_MAX] or None
    nota = (nota or "").strip()[:NOTA_MAX] or None
    with bd.transaccion() as c:
        c.ejecutar(
            "INSERT INTO operaciones (id, usuario_id, estado, nombre_archivo, observaciones, nota, creado_en, "
            "actualizado_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (operacion_id, usuario["id"], RECIBIDA, nombre_archivo, observaciones, nota, ahora, ahora),
        )
        registrar_evento(c, RECIBIDA, operacion_id, usuario["id"], f"{len(contenido)} bytes", origen_ip)

    def terminar(estado, motivo, detalle_evento=None, analisis=None):
        with bd.transaccion() as c:
            c.ejecutar(
                "UPDATE operaciones SET estado = ?, motivo = ?, antimalware = COALESCE(?, antimalware), "
                "actualizado_en = ? WHERE id = ?",
                (estado, motivo, analisis, iso(ahora_utc()), operacion_id),
            )
            registrar_evento(c, estado, operacion_id, usuario["id"], detalle_evento or motivo, origen_ip)
        return operacion_id

    # 1. Controles que no interpretan el PDF
    try:
        documento.validar_basico(contenido, cfg.TAMANO_MAXIMO_MB * 1024 * 1024)
    except documento.DocumentoRechazado as e:
        terminar(RECHAZADA, str(e))
        return Resultado(operacion_id, RECHAZADA, motivo=str(e))

    # 2. Antimalware antes de interpretar el contenido (ADR-012)
    analisis = antimalware.analizar(contenido, cfg.CLAMD_HOST, cfg.CLAMD_PUERTO)
    if analisis.estado == antimalware.INFECTADO:
        motivo = "El archivo fue bloqueado por el análisis antimalware."
        terminar(RECHAZADA, motivo, str(analisis), str(analisis))
        return Resultado(operacion_id, RECHAZADA, motivo=motivo)
    if analisis.estado != antimalware.LIMPIO and cfg.ANTIMALWARE_OBLIGATORIO:
        motivo = "No fue posible completar el análisis de seguridad. Intente más tarde."
        terminar(FALLIDA, motivo, str(analisis), str(analisis))
        return Resultado(operacion_id, FALLIDA, motivo=motivo)

    hash_original = documento.sha256(contenido)

    # Un PDF de solicitud en línea es auténtico si su huella está registrada: la DDT puede agregarle
    # una constancia (aclaración, validación). No se alteran sus validaciones.
    es_solicitud = datos.es_version_de_solicitud(bd, hash_original)

    # 3. ¿Es un PDF ya sellado por PFPA-FIRMA? Entonces se acumula un sello más.
    previa = datos.operacion_por_hash_procesado(bd, hash_original)
    sellos_previos = []
    try:
        if previa is not None:
            sellos_previos = datos.cadena_de_sellos(bd, previa)
            if any(op["usuario_id"] == usuario["id"] for op in sellos_previos):
                raise documento.DocumentoRechazado("Usted ya selló este documento.")
            if len(sellos_previos) >= cfg.SELLOS_MAXIMOS:
                raise documento.DocumentoRechazado(
                    f"El documento ya tiene el máximo de {cfg.SELLOS_MAXIMOS} sellos digitales.")
            paginas_totales = documento.validar_estructura(contenido, 10_000, cfg.FORMATO_CODIGO)
            paginas_base = previa["paginas_base"] or (paginas_totales - len(sellos_previos))
            previa_paginas_sellos = paginas_totales - paginas_base
            if paginas_base < 1 or previa_paginas_sellos < 1:
                raise documento.DocumentoRechazado("No fue posible identificar las hojas del formato sellado.")
        elif es_solicitud:
            paginas_base = documento.validar_estructura(contenido, 10_000)
        else:
            if documento.parece_sellado(contenido):
                raise documento.DocumentoRechazado(
                    "El documento tiene sellos digitales, pero fue modificado después de sellarse o no "
                    "corresponde a un registro de PFPA-FIRMA. Cargue el PDF sellado tal como se descargó.")
            paginas_base = documento.validar_estructura(contenido, cfg.PAGINAS_MAXIMAS, cfg.FORMATO_CODIGO)
    except documento.DocumentoRechazado as e:
        terminar(RECHAZADA, str(e), analisis=str(analisis))
        return Resultado(operacion_id, RECHAZADA, motivo=str(e))

    fecha = ahora_utc()
    anio = fecha.astimezone(documento.ZONA_MEXICO).year

    # 4. Folio: transacción propia, confirmada antes de continuar (no se reutiliza)
    with bd.transaccion() as c:
        numero = folio.asignar(c, cfg.FOLIO_NAMESPACE, anio)
        c.ejecutar(
            "UPDATE operaciones SET folio = ?, antimalware = ?, actualizado_en = ? WHERE id = ?",
            (numero, str(analisis), iso(ahora_utc()), operacion_id),
        )
        registrar_evento(c, "FOLIO_ASIGNADO", operacion_id, usuario["id"], numero, origen_ip)

    # 5. Evidencia, PDF procesado y conservación
    try:
        cadena = documento.construir_cadena(numero, usuario["id_externo"], usuario["usuario"], fecha, hash_original,
                                            nota=nota)
        firma_digital = llave.firmar(cadena)
        hoja = documento.generar_hoja_sellos(TITULO_CONSTANCIA, {
            "folio": numero, "validacion": "Constancia de la DDT", "nombre": usuario["nombre"],
            "fecha_utc": fecha, "firma": firma_digital, "nota": nota,
        })
        procesado = documento.ensamblar(contenido, hoja, numero)
        paginas_original = paginas_base + (previa_paginas_sellos if previa else 0)
        hash_procesado = documento.sha256(procesado)

        id_original, id_procesado = nuevo_id(), nuevo_id()
        ruta_original = almacen.guardar("ORIGINAL", anio, id_original, contenido)
        ruta_procesado = almacen.guardar("PROCESADO", anio, id_procesado, procesado)

        momento = iso(ahora_utc())
        with bd.transaccion() as c:
            for doc_id, tipo, h, datos_pdf, n, ruta in (
                (id_original, "ORIGINAL", hash_original, contenido, paginas_original, ruta_original),
                (id_procesado, "PROCESADO", hash_procesado, procesado, paginas_original + 1, ruta_procesado),
            ):
                c.ejecutar(
                    "INSERT INTO documentos (id, operacion_id, tipo, sha256, tamano, paginas, ruta, creado_en) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (doc_id, operacion_id, tipo, h, len(datos_pdf), n, ruta, momento),
                )
            c.ejecutar(
                "UPDATE operaciones SET estado = ?, evidencia_nombre = ?, evidencia_usuario = ?, evidencia_area = ?, "
                "evidencia_cargo = ?, fecha_sello = ?, cadena_digital = ?, firma_digital = ?, firma_llave_id = ?, "
                "operacion_previa_id = ?, paginas_base = ?, numero_sello = ?, actualizado_en = ? WHERE id = ?",
                (PROCESADA, usuario["nombre"], usuario["usuario"], usuario.get("area"), usuario.get("cargo"),
                 iso(fecha), cadena, firma_digital, llave.llave_id,
                 previa["id"] if previa else None, paginas_base, len(sellos_previos) + 1, momento, operacion_id),
            )
            registrar_evento(c, PROCESADA, operacion_id, usuario["id"], f"sha256 procesado {hash_procesado}", origen_ip)
    except Exception as e:
        log.exception("Falla al procesar la operación %s (%s)", operacion_id, numero)
        motivo = "Ocurrió un error interno al generar el documento. El folio quedó registrado; intente de nuevo."
        terminar(FALLIDA, motivo, f"{e.__class__.__name__}")
        return Resultado(operacion_id, FALLIDA, folio=numero, motivo=motivo)

    return Resultado(operacion_id, PROCESADA, folio=numero)


def marcar_entregada(bd, operacion_id, usuario_id, origen_ip=None):
    with bd.transaccion() as c:
        c.ejecutar(
            "UPDATE operaciones SET estado = ?, actualizado_en = ? WHERE id = ? AND estado = ?",
            (ENTREGADA, iso(ahora_utc()), operacion_id, PROCESADA),
        )
        registrar_evento(c, "DESCARGA", operacion_id, usuario_id, None, origen_ip)
