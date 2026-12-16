"""Capa de acceso a datos.

SQL portable entre SQLite (desarrollo y pruebas) y PostgreSQL (operación).
Las consultas se escriben con marcadores `?`; para PostgreSQL se traducen a `%s`.
"""

import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from importlib import resources


def ahora_utc():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def iso_preciso(dt=None):
    """Marca UTC con microsegundos: ordena sin empates operaciones del mismo segundo."""
    dt = dt or datetime.now(timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def nuevo_id():
    return str(uuid.uuid4())


class BaseDatos:
    def __init__(self, url):
        self.url = url
        if url.startswith("sqlite:///"):
            self.motor = "sqlite"
            self.ruta = url[len("sqlite:///"):]
            directorio = os.path.dirname(self.ruta)
            if directorio:
                os.makedirs(directorio, exist_ok=True)
        elif url.startswith(("postgresql://", "postgres://")):
            self.motor = "postgres"
        else:
            raise ValueError("URL de base de datos no soportada: use sqlite:/// o postgresql://")

    def _conectar(self):
        if self.motor == "sqlite":
            con = sqlite3.connect(self.ruta, timeout=30, isolation_level=None)
            con.row_factory = sqlite3.Row
            con.execute("PRAGMA foreign_keys = ON")
            con.execute("PRAGMA journal_mode = WAL")
            return con
        import psycopg  # dependencia solo en operación
        from psycopg.rows import dict_row

        return psycopg.connect(self.url, row_factory=dict_row)

    @contextmanager
    def transaccion(self):
        """Abre una conexión, ejecuta en una transacción y la cierra."""
        con = self._conectar()
        try:
            if self.motor == "sqlite":
                con.execute("BEGIN IMMEDIATE")
            yield _Cursor(con, self.motor)
            con.commit() if self.motor == "postgres" else con.execute("COMMIT")
        except BaseException:
            if self.motor == "sqlite":
                con.execute("ROLLBACK")
            else:
                con.rollback()
            raise
        finally:
            con.close()

    def inicializar(self):
        sql = resources.files("pfpa_firma").joinpath("esquema.sql").read_text(encoding="utf-8")
        sql = "\n".join(linea.split("--", 1)[0] for linea in sql.splitlines())  # sin comentarios
        sentencias = [s.strip() for s in sql.split(";") if s.strip() and not _solo_comentario(s)]
        with self.transaccion() as c:
            for s in sentencias:
                c.ejecutar(s)
            self._migrar(c)

    # Columnas agregadas después de la primera versión del esquema: (tabla, columna, tipo)
    COLUMNAS_NUEVAS = (
        ("operaciones", "operacion_previa_id", "TEXT"),
        ("operaciones", "paginas_base", "INTEGER"),
        ("operaciones", "numero_sello", "INTEGER"),
        ("operaciones", "observaciones", "TEXT"),
        ("usuarios", "es_ddt", "INTEGER"),
        ("usuarios", "grupos", "TEXT"),
        ("operaciones", "nota", "TEXT"),
    )

    def _migrar(self, c):
        for tabla, columna, tipo in self.COLUMNAS_NUEVAS:
            if self.motor == "sqlite":
                existentes = {f["name"] for f in c.todos(f"PRAGMA table_info({tabla})")}
                if columna not in existentes:
                    c.ejecutar(f"ALTER TABLE {tabla} ADD COLUMN {columna} {tipo}")
            else:
                c.ejecutar(f"ALTER TABLE {tabla} ADD COLUMN IF NOT EXISTS {columna} {tipo}")


def _solo_comentario(bloque):
    return all(linea.strip().startswith("--") or not linea.strip() for linea in bloque.splitlines())


class _Cursor:
    def __init__(self, con, motor):
        self.con = con
        self.motor = motor

    def _sql(self, sql):
        return sql.replace("?", "%s") if self.motor == "postgres" else sql

    def ejecutar(self, sql, parametros=()):
        cur = self.con.execute(self._sql(sql), parametros)
        return cur

    def uno(self, sql, parametros=()):
        fila = self.ejecutar(sql, parametros).fetchone()
        return dict(fila) if fila is not None else None

    def todos(self, sql, parametros=()):
        return [dict(f) for f in self.ejecutar(sql, parametros).fetchall()]


# ---------------------------------------------------------------- operaciones

def registrar_evento(c, tipo, operacion_id=None, usuario_id=None, detalle=None, origen_ip=None):
    c.ejecutar(
        "INSERT INTO eventos (id, operacion_id, usuario_id, tipo, detalle, origen_ip, creado_en) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (nuevo_id(), operacion_id, usuario_id, tipo, detalle, origen_ip, iso(ahora_utc())),
    )


def sincronizar_usuario(bd, identidad):
    """Crea o actualiza el usuario a partir de la identidad del DA. Devuelve su id interno."""
    ahora = iso(ahora_utc())
    with bd.transaccion() as c:
        fila = c.uno("SELECT id FROM usuarios WHERE id_externo = ?", (identidad.id_externo,))
        if fila:
            c.ejecutar(
                "UPDATE usuarios SET usuario = ?, nombre = ?, correo = ?, area = ?, cargo = ?, es_ddt = ?, "
                "grupos = ?, ultimo_acceso = ? WHERE id = ?",
                (identidad.usuario, identidad.nombre, identidad.correo, identidad.area, identidad.cargo,
                 int(identidad.es_ddt), ",".join(identidad.grupos), ahora, fila["id"]),
            )
            return fila["id"]
        usuario_id = nuevo_id()
        c.ejecutar(
            "INSERT INTO usuarios (id, id_externo, usuario, nombre, correo, area, cargo, es_ddt, grupos, creado_en, "
            "ultimo_acceso) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (usuario_id, identidad.id_externo, identidad.usuario, identidad.nombre,
             identidad.correo, identidad.area, identidad.cargo, int(identidad.es_ddt), ",".join(identidad.grupos),
             ahora, ahora),
        )
        return usuario_id


def obtener_usuario(bd, usuario_id):
    with bd.transaccion() as c:
        return c.uno("SELECT * FROM usuarios WHERE id = ?", (usuario_id,))


def operaciones_de_usuario(bd, usuario_id, limite=20, desplazamiento=0):
    """Operaciones del usuario, las más recientes primero."""
    with bd.transaccion() as c:
        return c.todos(
            "SELECT o.id, o.folio, o.estado, o.motivo, o.nombre_archivo, o.observaciones, o.creado_en, "
            "d.sha256 AS hash_original "
            "FROM operaciones o LEFT JOIN documentos d ON d.operacion_id = o.id AND d.tipo = 'ORIGINAL' "
            "WHERE o.usuario_id = ? ORDER BY o.creado_en DESC, o.id DESC LIMIT ? OFFSET ?",
            (usuario_id, limite, desplazamiento),
        )


def contar_operaciones_de_usuario(bd, usuario_id):
    with bd.transaccion() as c:
        return c.uno("SELECT COUNT(*) AS n FROM operaciones WHERE usuario_id = ?", (usuario_id,))["n"]


def operacion_con_procesado(bd, operacion_id):
    with bd.transaccion() as c:
        return c.uno(
            "SELECT o.*, d.ruta AS ruta_procesado, d.sha256 AS hash_procesado "
            "FROM operaciones o JOIN documentos d ON d.operacion_id = o.id AND d.tipo = 'PROCESADO' "
            "WHERE o.id = ?",
            (operacion_id,),
        )


def buscar_por_hash(bd, sha256):
    with bd.transaccion() as c:
        return c.todos(
            "SELECT d.tipo, o.folio, o.estado, o.evidencia_nombre, o.evidencia_usuario, o.fecha_sello, "
            "o.cadena_digital, o.firma_digital "
            "FROM documentos d JOIN operaciones o ON o.id = d.operacion_id WHERE d.sha256 = ?",
            (sha256,),
        )


def buscar_por_folio(bd, folio):
    with bd.transaccion() as c:
        return c.uno("SELECT * FROM operaciones WHERE folio = ?", (folio,))


def operacion_por_hash_procesado(bd, sha256):
    """Operación cuyo PDF sellado tiene exactamente esta huella (o None)."""
    with bd.transaccion() as c:
        return c.uno(
            "SELECT o.* FROM documentos d JOIN operaciones o ON o.id = d.operacion_id "
            "WHERE d.tipo = 'PROCESADO' AND d.sha256 = ? AND o.estado IN ('PROCESADA', 'ENTREGADA')",
            (sha256,),
        )


def cadena_de_sellos(bd, operacion):
    """Operaciones que sellaron el mismo documento, de la primera a `operacion`."""
    cadena = [operacion]
    with bd.transaccion() as c:
        while cadena[0].get("operacion_previa_id"):
            previa = c.uno("SELECT * FROM operaciones WHERE id = ?", (cadena[0]["operacion_previa_id"],))
            if previa is None:
                break
            cadena.insert(0, previa)
    return cadena


def es_version_de_solicitud(bd, sha256):
    with bd.transaccion() as c:
        return c.uno("SELECT 1 AS si FROM solicitud_versiones WHERE sha256 = ?", (sha256,)) is not None


def documentos_de_usuario(bd, usuario_id, limite=20, desplazamiento=0):
    """Mis documentos: PDF sellados por carga y solicitudes en línea (capturadas o validadas por el usuario),
    los más recientes primero."""
    sql = (
        "SELECT * FROM ("
        " SELECT 'PDF' AS tipo, o.id, o.folio, o.estado, o.motivo, o.nombre_archivo AS nombre,"
        "        COALESCE(o.nota, o.observaciones) AS observaciones, o.creado_en AS fecha, NULL AS formato_codigo, 0 AS sellos, 0 AS requeridos,"
        "        1 AS propia"
        " FROM operaciones o WHERE o.usuario_id = ?"
        " UNION ALL"
        " SELECT 'SOLICITUD' AS tipo, s.id, s.folio, s.estado, NULL AS motivo, s.formato_codigo AS nombre,"
        "        s.observaciones, COALESCE(v.ultima, s.actualizado_en) AS fecha, s.formato_codigo,"
        "        (SELECT COUNT(*) FROM validaciones x WHERE x.solicitud_id = s.id) AS sellos, 0 AS requeridos,"
        "        CASE WHEN s.usuario_id = ? THEN 1 ELSE 0 END AS propia"
        " FROM solicitudes s"
        " LEFT JOIN (SELECT solicitud_id, MAX(creado_en) AS ultima FROM validaciones GROUP BY solicitud_id) v"
        "        ON v.solicitud_id = s.id"
        " WHERE s.usuario_id = ? OR EXISTS (SELECT 1 FROM validaciones y WHERE y.solicitud_id = s.id"
        "                                   AND y.usuario_id = ?)"
        ") t ORDER BY fecha DESC, id DESC LIMIT ? OFFSET ?"
    )
    with bd.transaccion() as c:
        return c.todos(sql, (usuario_id, usuario_id, usuario_id, usuario_id, limite, desplazamiento))


def contar_documentos_de_usuario(bd, usuario_id):
    with bd.transaccion() as c:
        a = c.uno("SELECT COUNT(*) AS n FROM operaciones WHERE usuario_id = ?", (usuario_id,))["n"]
        b = c.uno("SELECT COUNT(*) AS n FROM solicitudes s WHERE s.usuario_id = ? OR EXISTS "
                  "(SELECT 1 FROM validaciones y WHERE y.solicitud_id = s.id AND y.usuario_id = ?)",
                  (usuario_id, usuario_id))["n"]
    return a + b


def buscar_version_solicitud(bd, sha256):
    with bd.transaccion() as c:
        return c.uno(
            "SELECT v.version, s.folio, s.estado, s.formato_codigo FROM solicitud_versiones v "
            "JOIN solicitudes s ON s.id = v.solicitud_id WHERE v.sha256 = ?", (sha256,))


def buscar_validacion_por_firma(bd, firma):
    with bd.transaccion() as c:
        return c.uno(
            "SELECT v.*, s.folio FROM validaciones v JOIN solicitudes s ON s.id = v.solicitud_id "
            "WHERE v.firma_digital = ?", (firma,))
