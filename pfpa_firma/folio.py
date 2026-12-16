"""Foliado transaccional (ADR-013, RF-MVP-005).

Formato: NAMESPACE-AAAA-NNNNNN. Consecutivo independiente por namespace y año.
La asignación es una sola sentencia UPDATE ... RETURNING, atómica tanto en
SQLite como en PostgreSQL. El folio asignado nunca se reutiliza: la transacción
del folio se confirma antes de continuar con el procesamiento.
"""

import re

PATRON_NAMESPACE = re.compile(r"^[A-Z]{2,10}$")


class FolioAgotado(Exception):
    pass


def formatear(namespace, anio, consecutivo):
    return f"{namespace}-{anio:04d}-{consecutivo:06d}"


def asignar(c, namespace, anio):
    """Asigna el siguiente folio dentro de una transacción abierta `c`."""
    if not PATRON_NAMESPACE.match(namespace):
        raise ValueError(f"Namespace inválido: {namespace!r}")
    c.ejecutar(
        "INSERT INTO contadores_folio (namespace, anio, ultimo) VALUES (?, ?, 0) "
        "ON CONFLICT (namespace, anio) DO NOTHING",
        (namespace, anio),
    )
    fila = c.uno(
        "UPDATE contadores_folio SET ultimo = ultimo + 1 WHERE namespace = ? AND anio = ? RETURNING ultimo",
        (namespace, anio),
    )
    consecutivo = fila["ultimo"]
    if consecutivo > 999999:
        raise FolioAgotado(f"Se agotó el consecutivo {namespace}-{anio}")
    return formatear(namespace, anio, consecutivo)
