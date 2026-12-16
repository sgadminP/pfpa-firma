"""Motor de formatos: cada formato se describe en un JSON (pfpa_firma/formatos/<codigo>.json)
y de esa definición salen el formulario web, la validación y el PDF.

Agregar un formato nuevo = escribir su definición; no requiere programar.

Tipos de campo:
  texto, texto_largo, correo, fecha, opciones, casilla
  tabla             renglones repetidos: `columnas` (texto u opciones), `filas` (máximo),
                    `minimo` (renglones llenos), `obligatorias` (columnas requeridas en un renglón usado)
  fecha_automatica  la fecha del sellado; no se captura
  sesion_nombre     nombre del usuario autenticado (Directorio Activo); no editable
  sesion_correo     correo del usuario autenticado; no editable

Condiciones (`visible_si` en secciones y campos, `requerida_si` en validaciones):
{"campo": [valores aceptados], ...}: todas deben cumplirse.
{"$alguno": [condición, condición, ...]}: basta con que se cumpla una.
Un campo o sección oculto no se valida y su valor se descarta.

Reglas de sección: al_menos_uno, todos_o_ninguno, fecha_orden (`desde` <= `hasta`), distintos,
prohibido (combinación `si` no permitida),
todas con `visible_si` opcional.

Validaciones (sellos) requeridas: la primera es la de quien captura. Las demás se reconocen por
`correo_de` (campo con el correo de esa persona) o por `grupo` (grupo del Directorio Activo:
DDT, MESA, DRMSG; `grupos` para varios). `caracter` (Solicita, Valida, Enterado...) describe
el sello en la ruta de sellos. `requerida_si` o `requerida_si_lleno` las vuelven condicionales; `despues_de`
(lista de roles) exige que esos sellos existan antes, cuando son requeridos.
"""

import json
import re
from datetime import date
from functools import lru_cache
from importlib import resources

LARGO = {"texto": 200, "correo": 120, "texto_largo": 1500}
PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PATRON_CODIGO = re.compile(r"^[A-Z]{2,6}-[A-Z]{2,4}-\d{3}$")
TIPOS_CAPTURA = {"texto", "texto_largo", "correo", "fecha", "opciones", "casilla", "tabla"}


class FormatoNoEncontrado(Exception):
    pass


@lru_cache(maxsize=None)
def cargar(codigo):
    if not PATRON_CODIGO.match(codigo or ""):
        raise FormatoNoEncontrado(codigo)
    archivo = resources.files("pfpa_firma").joinpath(f"formatos/{codigo}.json")
    if not archivo.is_file():
        raise FormatoNoEncontrado(codigo)
    return json.loads(archivo.read_text(encoding="utf-8"))


def listar():
    carpeta = resources.files("pfpa_firma").joinpath("formatos")
    codigos = sorted(p.name[:-5] for p in carpeta.iterdir() if p.name.endswith(".json"))
    return [cargar(c) for c in codigos]


def campos(defn):
    for seccion in defn["secciones"]:
        for campo in seccion["campos"]:
            yield seccion, campo


def _cumple(condicion, datos):
    if not condicion:
        return True
    for clave, valores in condicion.items():
        if clave == "$alguno":
            if not any(_cumple(c, datos) for c in valores):
                return False
        elif datos.get(clave) not in valores:
            return False
    return True


def condicion_propia(campo, datos):
    """Solo la condición del propio campo (sin la de su sección)."""
    return _cumple(campo.get("visible_si"), datos)


def seccion_visible(seccion, datos):
    return _cumple(seccion.get("visible_si"), datos)


def campo_visible(seccion, campo, datos):
    return seccion_visible(seccion, datos) and _cumple(campo.get("visible_si"), datos)


def normalizar(defn, formulario, usuario):
    """Convierte lo recibido del formulario web en datos tipados y limpios.

    `formulario`: mapeo nombre → valor (request.form). `usuario`: fila del usuario en sesión.
    Los campos ocultos por sus condiciones se vacían.
    """
    datos = {}
    for _, campo in campos(defn):
        tipo, clave = campo["tipo"], campo["id"]
        if tipo == "casilla":
            datos[clave] = formulario.get(clave) in ("on", "1", "true", True)
        elif tipo in ("texto", "texto_largo", "correo"):
            valor = (formulario.get(clave) or "").strip()
            if tipo != "texto_largo":
                valor = re.sub(r"\s+", " ", valor)
            datos[clave] = valor[:LARGO[tipo]]
        elif tipo == "opciones":
            valor = formulario.get(clave) or ""
            datos[clave] = valor if valor in campo["opciones"] else ""
        elif tipo == "fecha":
            valor = (formulario.get(clave) or "").strip()
            try:
                datos[clave] = date.fromisoformat(valor).isoformat()
            except ValueError:
                datos[clave] = ""
        elif tipo == "tabla":
            datos[clave] = _normalizar_tabla(campo, formulario)
        elif tipo == "sesion_nombre":
            datos[clave] = usuario["nombre"]
        elif tipo == "sesion_correo":
            datos[clave] = usuario.get("correo") or ""
    # Las condiciones se evalúan sobre los datos ya tipados; se repite hasta estabilizar
    # porque un campo oculto puede ocultar a otros.
    for _ in range(3):
        for seccion, campo in campos(defn):
            if campo["tipo"] in TIPOS_CAPTURA and not campo_visible(seccion, campo, datos):
                datos[campo["id"]] = {"casilla": False, "tabla": []}.get(campo["tipo"], "")
    return datos


def _normalizar_tabla(campo, formulario):
    """Lee los renglones `<id>-<n>-<columna>`; descarta los vacíos y conserva el orden."""
    filas = []
    for n in range(campo["filas"]):
        fila = {}
        for col in campo["columnas"]:
            valor = re.sub(r"\s+", " ", (formulario.get(f"{campo['id']}-{n}-{col['id']}") or "").strip())[:120]
            if col.get("tipo") == "opciones" and valor not in col["opciones"]:
                valor = ""
            fila[col["id"]] = valor
        if any(fila.values()):
            filas.append(fila)
    return filas


def valores_formulario(defn, datos):
    """Datos guardados → nombres de campo del formulario web (para volver a mostrarlos)."""
    plano = dict(datos)
    for _, campo in campos(defn):
        if campo["tipo"] == "tabla":
            for n, fila in enumerate(datos.get(campo["id"]) or []):
                for col, valor in fila.items():
                    plano[f"{campo['id']}-{n}-{col}"] = valor
    return plano


def validar(defn, datos):
    """Devuelve (errores_por_campo, errores_generales). Vacíos = válido."""
    errores, generales = {}, []
    for seccion, campo in campos(defn):
        if campo["tipo"] not in TIPOS_CAPTURA or not campo_visible(seccion, campo, datos):
            continue
        valor = datos.get(campo["id"])
        if campo["tipo"] == "tabla":
            minimo = campo.get("minimo", 0)
            if len(valor or []) < minimo:
                errores[campo["id"]] = f"Capture al menos {minimo} renglón(es)."
            for fila in valor or []:
                faltan = [c["etiqueta"] for c in campo["columnas"]
                          if c["id"] in campo.get("obligatorias", []) and not fila.get(c["id"])]
                if faltan:
                    errores[campo["id"]] = "En cada renglón capturado complete: " + ", ".join(faltan) + "."
                    break
            continue
        if campo.get("requerido") and valor in ("", None, False):
            errores[campo["id"]] = "Este dato es obligatorio."
        elif campo["tipo"] == "correo" and valor and not PATRON_CORREO.match(valor):
            errores[campo["id"]] = "Escriba un correo válido."
    for seccion in defn["secciones"]:
        if not seccion_visible(seccion, datos):
            continue
        for regla in seccion.get("reglas", []):
            if not _cumple(regla.get("visible_si"), datos):
                continue
            llenos = [bool(datos.get(c)) for c in regla.get("campos", [])]
            if regla["tipo"] == "al_menos_uno" and not any(llenos):
                generales.append(regla["mensaje"])
            if regla["tipo"] == "prohibido":
                if _cumple(regla["si"], datos):
                    generales.append(regla["mensaje"])
                    errores.setdefault(regla.get("campo") or next(iter(regla["si"])), regla["mensaje"])
                continue
            if regla["tipo"] == "distintos":
                a, b = (str(datos.get(c) or "").strip().lower() for c in regla["campos"])
                if a and b and a == b:
                    generales.append(regla["mensaje"])
                    errores.setdefault(regla["campos"][0], regla["mensaje"])
                continue
            if regla["tipo"] == "fecha_orden":
                desde, hasta = datos.get(regla["desde"]), datos.get(regla["hasta"])
                if desde and hasta and hasta < desde:
                    generales.append(regla["mensaje"])
                    errores.setdefault(regla["hasta"], regla["mensaje"])
                continue
            elif regla["tipo"] == "todos_o_ninguno" and any(llenos) and not all(llenos):
                generales.append(regla["mensaje"])
                for c, lleno in zip(regla["campos"], llenos):
                    if not lleno:
                        errores.setdefault(c, "Complete este dato.")
    return errores, generales


NOMBRE_GRUPO = {
    "DDT": "Titular o jefe de departamento de la DDT",
    "MESA": "Mesa de servicio de la DDT",
    "DRMSG": "Dirección de Recursos Materiales y Servicios Generales",
}


def grupos_de_validacion(v):
    """Grupos del DA que pueden dar una validación (`grupo` o `grupos`)."""
    if v.get("grupos"):
        return list(v["grupos"])
    return [v["grupo"]] if v.get("grupo") else []


def quien_valida(v, datos):
    """Texto de quién da el sello: la persona capturada en el formato o los grupos autorizados."""
    if v.get("correo_de"):
        nombre = datos.get(v.get("nombre_de", ""), "") or ""
        correo = datos.get(v["correo_de"], "") or ""
        return f"{nombre} ({correo})" if nombre and correo else (correo or "Persona indicada en el formato")
    grupos = grupos_de_validacion(v)
    if grupos:
        return " o ".join(NOMBRE_GRUPO.get(g, g) for g in grupos)
    return "Quien captura el formato"


def campo_fecha(defn):
    """El campo `fecha_automatica` del formato (la fecha del sellado), o None."""
    return next((c for _, c in campos(defn) if c["tipo"] == "fecha_automatica"), None)


def validaciones_requeridas(defn, datos):
    """Roles que deben sellar este documento según sus datos (orden de la definición)."""
    roles = []
    for v in defn["validaciones"]:
        campo = v.get("requerida_si_lleno")
        if campo and not datos.get(campo):
            continue
        if not _cumple(v.get("requerida_si"), datos):
            continue
        roles.append(v)
    return roles


def valor_legible(campo, valor):
    if campo["tipo"] == "casilla":
        return "Sí" if valor else "No"
    if campo["tipo"] in ("fecha", "fecha_automatica") and valor:
        try:
            return date.fromisoformat(valor).strftime("%d/%m/%Y")
        except ValueError:
            return valor
    return valor or ""
