"""Solicitudes capturadas en línea (motor de formatos) y sus validaciones.

Ciclo de vida:
  BORRADOR       el solicitante captura y guarda; puede editar.
  EN_VALIDACION  el solicitante selló: se asignó el folio, se generó el PDF del formato y la
                 primera hoja de SELLOS DIGITALES. Ya no se edita.
  COMPLETA       todas las validaciones requeridas tienen su sello.

El folio es el de la solicitud: todas sus validaciones comparten el mismo folio.

Validaciones posteriores (designado, DDT): el validador carga el PDF que recibió. Solo se acepta
si es idéntico (huella SHA-256) a la versión más reciente registrada; el sistema identifica qué
validación le corresponde por su identidad (correo del designado, grupo de la DDT). El orden
entre validaciones pendientes no importa.

PDF de la versión n = PDF del formato (versión 0) + n hojas de SELLOS DIGITALES.
"""

import io
import json
import logging
from dataclasses import dataclass, field

from pypdf import PdfReader

from . import documento, folio, formulario_pdf
from . import motor_formatos as mf
from .datos import ahora_utc, iso, iso_preciso, nuevo_id, registrar_evento

BORRADOR = "BORRADOR"
EN_VALIDACION = "EN_VALIDACION"
COMPLETA = "COMPLETA"
VERSION_CADENA = "2.0"

log = logging.getLogger(__name__)


class SolicitudRechazada(Exception):
    """Mensaje apto para el usuario."""


@dataclass
class ResultadoCaptura:
    solicitud_id: str = None
    errores: dict = field(default_factory=dict)
    generales: list = field(default_factory=list)

    @property
    def valido(self):
        return not self.errores and not self.generales


# ------------------------------------------------------------------ consultas

def obtener(bd, solicitud_id):
    with bd.transaccion() as c:
        s = c.uno("SELECT * FROM solicitudes WHERE id = ?", (solicitud_id,))
    if s:
        s["datos"] = json.loads(s["datos"])
    return s


def validaciones_de(bd, solicitud_id):
    with bd.transaccion() as c:
        return c.todos("SELECT * FROM validaciones WHERE solicitud_id = ? ORDER BY numero", (solicitud_id,))


def ultima_version(bd, solicitud_id):
    with bd.transaccion() as c:
        return c.uno("SELECT * FROM solicitud_versiones WHERE solicitud_id = ? ORDER BY version DESC LIMIT 1",
                     (solicitud_id,))


def version_por_hash(bd, sha256):
    with bd.transaccion() as c:
        return c.uno("SELECT * FROM solicitud_versiones WHERE sha256 = ?", (sha256,))


def grupos_de(usuario):
    return set(filter(None, (usuario.get("grupos") or "").split(",")))


def puede_consultar(bd, solicitud, usuario):
    """Creador, cualquier validador de la solicitud, o personal de la DDT o de la mesa."""
    if solicitud["usuario_id"] == usuario["id"] or grupos_de(usuario) & {"DDT", "MESA"}:
        return True
    return any(v["usuario_id"] == usuario["id"] for v in validaciones_de(bd, solicitud["id"]))


def pendientes(defn, solicitud, hechas):
    roles_hechos = {v["rol"] for v in hechas}
    return [v for v in mf.validaciones_requeridas(defn, solicitud["datos"]) if v["rol"] not in roles_hechos]


# ------------------------------------------------------------------ captura

def guardar_borrador(bd, usuario, codigo, formulario, observaciones="", solicitud_id=None, origen_ip=None):
    defn = mf.cargar(codigo)
    datos = mf.normalizar(defn, formulario, usuario)
    observaciones = (observaciones or "").strip()[:500] or None
    ahora = iso_preciso()
    with bd.transaccion() as c:
        if solicitud_id:
            actual = c.uno("SELECT * FROM solicitudes WHERE id = ?", (solicitud_id,))
            if not actual or actual["usuario_id"] != usuario["id"] or actual["estado"] != BORRADOR:
                raise SolicitudRechazada("La solicitud no existe o ya no puede modificarse.")
            c.ejecutar("UPDATE solicitudes SET datos = ?, observaciones = ?, actualizado_en = ? WHERE id = ?",
                       (json.dumps(datos, ensure_ascii=False), observaciones, ahora, solicitud_id))
        else:
            solicitud_id = nuevo_id()
            c.ejecutar(
                "INSERT INTO solicitudes (id, formato_codigo, formato_version, usuario_id, estado, datos, "
                "observaciones, creado_en, actualizado_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (solicitud_id, defn["codigo"], defn["version"], usuario["id"], BORRADOR,
                 json.dumps(datos, ensure_ascii=False), observaciones, ahora, ahora),
            )
        registrar_evento(c, "BORRADOR_GUARDADO", None, usuario["id"], f"{defn['codigo']} {solicitud_id}", origen_ip)
    errores, generales = mf.validar(defn, datos)
    return ResultadoCaptura(solicitud_id, errores, generales)


def eliminar_borrador(bd, usuario, solicitud_id):
    with bd.transaccion() as c:
        c.ejecutar("DELETE FROM solicitudes WHERE id = ? AND usuario_id = ? AND estado = ?",
                   (solicitud_id, usuario["id"], BORRADOR))


# ------------------------------------------------------------------ sellado

def sellar(bd, almacen, cfg, llave, usuario, solicitud_id, origen_ip=None):
    """Primera validación (solicitante): asigna folio, genera el PDF del formato y su primer sello."""
    solicitud = obtener(bd, solicitud_id)
    if not solicitud or solicitud["usuario_id"] != usuario["id"] or solicitud["estado"] != BORRADOR:
        raise SolicitudRechazada("La solicitud no existe o ya fue sellada.")
    defn = mf.cargar(solicitud["formato_codigo"])
    errores, generales = mf.validar(defn, solicitud["datos"])
    if errores or generales:
        return ResultadoCaptura(solicitud_id, errores, generales)

    fecha = ahora_utc()
    anio = fecha.astimezone(documento.ZONA_MEXICO).year
    datos = dict(solicitud["datos"])
    campo_fecha = mf.campo_fecha(defn)
    if campo_fecha:
        datos[campo_fecha["id"]] = fecha.astimezone(documento.ZONA_MEXICO).date().isoformat()
    # Los datos de sesión se fijan al sellar con la identidad vigente.
    for _, campo in mf.campos(defn):
        if campo["tipo"] == "sesion_nombre":
            datos[campo["id"]] = usuario["nombre"]
        elif campo["tipo"] == "sesion_correo":
            datos[campo["id"]] = usuario.get("correo") or ""

    with bd.transaccion() as c:
        # Reserva atómica: solo un sellado gana aunque se pulse dos veces.
        cambio = c.ejecutar("UPDATE solicitudes SET estado = ?, actualizado_en = ? WHERE id = ? AND estado = ?",
                            (EN_VALIDACION, iso_preciso(), solicitud_id, BORRADOR))
        if cambio.rowcount != 1:
            raise SolicitudRechazada("La solicitud ya fue sellada.")
        numero = folio.asignar(c, cfg.FOLIO_NAMESPACE, anio)
        c.ejecutar("UPDATE solicitudes SET folio = ?, datos = ?, sellada_en = ? WHERE id = ?",
                   (numero, json.dumps(datos, ensure_ascii=False), iso(fecha), solicitud_id))
        registrar_evento(c, "FOLIO_ASIGNADO", None, usuario["id"], f"{numero} {solicitud_id}", origen_ip)

    try:
        base = formulario_pdf.generar(defn, datos, numero)
        _guardar_version(bd, almacen, solicitud_id, 0, base, anio)
        rol = mf.validaciones_requeridas(defn, datos)[0]
        _sellar_rol(bd, almacen, cfg, llave, usuario, {**solicitud, "folio": numero, "datos": datos}, defn, rol,
                    base, fecha, anio, origen_ip)
    except Exception:
        # Se regresa a borrador para que pueda intentarse de nuevo. El folio consumido no se reutiliza;
        # queda en la bitácora.
        log.exception("Falla al sellar la solicitud %s (folio %s)", solicitud_id, numero)
        with bd.transaccion() as c:
            c.ejecutar("DELETE FROM validaciones WHERE solicitud_id = ?", (solicitud_id,))
            c.ejecutar("DELETE FROM solicitud_versiones WHERE solicitud_id = ?", (solicitud_id,))
            c.ejecutar("UPDATE solicitudes SET estado = ?, folio = NULL, sellada_en = NULL WHERE id = ?",
                       (BORRADOR, solicitud_id))
            registrar_evento(c, "SELLADO_FALLIDO", None, usuario["id"], f"folio descartado {numero}", origen_ip)
        raise SolicitudRechazada("Ocurrió un error interno al generar el documento. Intente de nuevo.")
    return ResultadoCaptura(solicitud_id)


def identificar(bd, usuario, contenido):
    """Para un PDF cargado por un validador: devuelve (solicitud, version, rol) o rechaza con motivo."""
    version = version_por_hash(bd, documento.sha256(contenido))
    if version is None:
        raise SolicitudRechazada(
            "El documento no corresponde a ninguna solicitud registrada o fue modificado después de "
            "descargarse. Cargue el PDF tal como lo recibió.")
    if version["version"] == 0:
        raise SolicitudRechazada("El documento no tiene sellos digitales.")
    solicitud = obtener(bd, version["solicitud_id"])
    if version["version"] != ultima_version(bd, solicitud["id"])["version"]:
        raise SolicitudRechazada(
            f"Existe una versión más reciente de la solicitud {solicitud['folio']} con más sellos. "
            "Solicite el PDF más reciente.")
    if solicitud["estado"] == COMPLETA:
        raise SolicitudRechazada(f"La solicitud {solicitud['folio']} ya tiene todas sus validaciones.")
    hechas = validaciones_de(bd, solicitud["id"])
    if any(v["usuario_id"] == usuario["id"] for v in hechas):
        raise SolicitudRechazada(f"Usted ya validó la solicitud {solicitud['folio']}.")
    defn = mf.cargar(solicitud["formato_codigo"])
    por_hacer = pendientes(defn, solicitud, hechas)
    rol = _rol_para(usuario, solicitud, por_hacer)
    if rol is not None:
        faltan = _antecedentes_pendientes(defn, solicitud, rol, hechas)
        if faltan:
            raise SolicitudRechazada(
                f"Su validación como {rol['etiqueta']} procede después de: {', '.join(faltan)}. "
                f"Espere el PDF con esos sellos.")
    if rol is None:
        nombres = ", ".join(v["etiqueta"] for v in por_hacer) or "ninguna"
        raise SolicitudRechazada(
            f"Su usuario no corresponde a ninguna validación pendiente de la solicitud {solicitud['folio']} "
            f"(pendientes: {nombres}).")
    return solicitud, version, rol


def _antecedentes_pendientes(defn, solicitud, rol, hechas):
    """Etiquetas de las validaciones requeridas que deben ir antes de `rol` (`despues_de`) y aún faltan."""
    hechos = {v["rol"] for v in hechas}
    requeridas = {v["rol"]: v for v in mf.validaciones_requeridas(defn, solicitud["datos"])}
    return [requeridas[r]["etiqueta"] for r in rol.get("despues_de", [])
            if r in requeridas and r not in hechos]


def _rol_para(usuario, solicitud, por_hacer):
    correo = (usuario.get("correo") or "").strip().lower()
    for v in por_hacer:
        campo_correo = v.get("correo_de")
        if campo_correo and correo and correo == (solicitud["datos"].get(campo_correo) or "").strip().lower():
            return v
    grupos = grupos_de(usuario)
    for v in por_hacer:
        if grupos & set(mf.grupos_de_validacion(v)):
            return v
    return None


def validar(bd, almacen, cfg, llave, usuario, solicitud_id, version_numero, origen_ip=None):
    """Agrega el sello del usuario a la versión indicada (debe seguir siendo la más reciente)."""
    actual = ultima_version(bd, solicitud_id)
    if actual is None or actual["version"] != version_numero:
        raise SolicitudRechazada("La solicitud cambió mientras la revisaba. Cargue de nuevo el PDF más reciente.")
    contenido = almacen.leer(actual["ruta"])
    solicitud, _, rol = identificar(bd, usuario, contenido)
    defn = mf.cargar(solicitud["formato_codigo"])
    fecha = ahora_utc()
    _sellar_rol(bd, almacen, cfg, llave, usuario, solicitud, defn, rol, contenido, fecha,
                fecha.astimezone(documento.ZONA_MEXICO).year, origen_ip)
    return solicitud["folio"], rol


def _sellar_rol(bd, almacen, cfg, llave, usuario, solicitud, defn, rol, entrada, fecha, anio, origen_ip):
    hechas = validaciones_de(bd, solicitud["id"])
    numero_val = len(hechas) + 1
    hash_entrada = documento.sha256(entrada)
    with bd.transaccion() as c:
        base = c.uno("SELECT sha256 FROM solicitud_versiones WHERE solicitud_id = ? AND version = 0",
                     (solicitud["id"],))["sha256"]
    campos = [VERSION_CADENA, solicitud["folio"], rol["rol"], str(numero_val), usuario["id_externo"],
              usuario["usuario"], iso(fecha), base, hash_entrada]
    cadena = "||" + "|".join(documento._limpiar_campo(x) for x in campos) + "||"
    firma = llave.firmar(cadena)
    hoja = documento.generar_hoja_sellos(defn["titulo"], {
        "folio": solicitud["folio"],
        "validacion": " · ".join(x for x in (str(numero_val), rol.get("caracter"), rol["etiqueta"]) if x),
        "nombre": usuario["nombre"], "fecha_utc": fecha, "firma": firma,
    })
    nuevo = documento.ensamblar(entrada, hoja, solicitud["folio"])

    with bd.transaccion() as c:
        c.ejecutar(
            "INSERT INTO validaciones (id, solicitud_id, numero, rol, usuario_id, evidencia_nombre, evidencia_usuario, "
            "fecha_sello, cadena_digital, firma_digital, firma_llave_id, hash_entrada, creado_en) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (nuevo_id(), solicitud["id"], numero_val, rol["rol"], usuario["id"], usuario["nombre"],
             usuario["usuario"], iso(fecha), cadena, firma, llave.llave_id, hash_entrada, iso_preciso()),
        )
        registrar_evento(c, f"VALIDACION_{rol['rol']}", None, usuario["id"], solicitud["folio"], origen_ip)
    _guardar_version(bd, almacen, solicitud["id"], numero_val, nuevo, anio)

    if not pendientes(defn, solicitud, validaciones_de(bd, solicitud["id"])):
        with bd.transaccion() as c:
            c.ejecutar("UPDATE solicitudes SET estado = ?, actualizado_en = ? WHERE id = ?",
                       (COMPLETA, iso_preciso(), solicitud["id"]))
    else:
        with bd.transaccion() as c:
            c.ejecutar("UPDATE solicitudes SET actualizado_en = ? WHERE id = ?", (iso_preciso(), solicitud["id"]))


def _guardar_version(bd, almacen, solicitud_id, version, contenido, anio):
    doc_id = nuevo_id()
    ruta = almacen.guardar("SOLICITUD", anio, doc_id, contenido)
    with bd.transaccion() as c:
        c.ejecutar(
            "INSERT INTO solicitud_versiones (id, solicitud_id, version, sha256, ruta, paginas, creado_en) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (doc_id, solicitud_id, version, documento.sha256(contenido), ruta,
             len(PdfReader(io.BytesIO(contenido)).pages), iso_preciso()),
        )
