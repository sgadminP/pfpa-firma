"""Almacenamiento documental en disco, separado de la base de datos (ADR-002).

Los archivos se nombran por UUID, nunca por el nombre que trae el usuario.
Los originales se dejan en solo lectura (ADR-006).
"""

import os
import stat
import tempfile


class Almacenamiento:
    def __init__(self, raiz):
        self.raiz = os.path.abspath(raiz)
        os.makedirs(self.raiz, exist_ok=True)

    def guardar(self, tipo, anio, documento_id, contenido):
        """Escribe de forma atómica y devuelve la ruta relativa."""
        relativa = os.path.join(tipo.lower(), str(anio), f"{documento_id}.pdf")
        destino = self._absoluta(relativa)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        if os.path.exists(destino):
            raise FileExistsError(relativa)
        descriptor, temporal = tempfile.mkstemp(dir=os.path.dirname(destino), suffix=".tmp")
        try:
            with os.fdopen(descriptor, "wb") as f:
                f.write(contenido)
                f.flush()
                os.fsync(f.fileno())
            os.chmod(temporal, stat.S_IRUSR | stat.S_IRGRP)  # 0440
            os.replace(temporal, destino)
        except BaseException:
            if os.path.exists(temporal):
                os.remove(temporal)
            raise
        return relativa

    def leer(self, relativa):
        with open(self._absoluta(relativa), "rb") as f:
            return f.read()

    def _absoluta(self, relativa):
        ruta = os.path.abspath(os.path.join(self.raiz, relativa))
        if os.path.commonpath([ruta, self.raiz]) != self.raiz:
            raise ValueError("Ruta fuera del almacenamiento documental")
        return ruta
