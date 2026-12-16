-- Esquema de PFPA-FIRMA (MVP).
-- SQL compatible con SQLite (desarrollo) y PostgreSQL (operación).
-- Las fechas se guardan en UTC, formato ISO 8601.

CREATE TABLE IF NOT EXISTS usuarios (
    id            TEXT PRIMARY KEY,          -- UUID interno
    id_externo    TEXT NOT NULL UNIQUE,      -- objectGUID del Directorio Activo
    usuario       TEXT NOT NULL,             -- sAMAccountName
    nombre        TEXT NOT NULL,
    correo        TEXT,
    area          TEXT,
    cargo         TEXT,
    creado_en     TEXT NOT NULL,
    ultimo_acceso TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS contadores_folio (
    namespace TEXT NOT NULL,
    anio      INTEGER NOT NULL,
    ultimo    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (namespace, anio)
);

CREATE TABLE IF NOT EXISTS operaciones (
    id              TEXT PRIMARY KEY,        -- UUID interno
    folio           TEXT UNIQUE,             -- se asigna solo si el documento pasa la validación
    usuario_id      TEXT NOT NULL REFERENCES usuarios(id),
    estado          TEXT NOT NULL,           -- RECIBIDA, RECHAZADA, PROCESADA, ENTREGADA, FALLIDA
    motivo          TEXT,
    nombre_archivo  TEXT,
    observaciones   TEXT,                    -- nota opcional del usuario, solo para su consulta
    nota            TEXT,                    -- nota de la DDT impresa en el sello y firmada
    -- Instantánea de la identidad mostrada en la evidencia (docs/08 §10)
    evidencia_nombre  TEXT,
    evidencia_usuario TEXT,
    evidencia_area    TEXT,
    evidencia_cargo   TEXT,
    fecha_sello     TEXT,                    -- instante UTC impreso en la hoja
    cadena_digital  TEXT,
    firma_digital   TEXT,                    -- RSA/SHA-256 de la cadena, Base64
    firma_llave_id  TEXT,
    antimalware     TEXT,
    -- Sellos acumulados: operación cuyo PDF sellado se volvió a sellar
    operacion_previa_id TEXT REFERENCES operaciones(id),
    paginas_base    INTEGER,                 -- hojas del formato, sin hojas de sellos
    numero_sello    INTEGER,                 -- 1 = primer sello del documento
    creado_en       TEXT NOT NULL,
    actualizado_en  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_operaciones_usuario ON operaciones(usuario_id, creado_en);

CREATE TABLE IF NOT EXISTS documentos (
    id            TEXT PRIMARY KEY,          -- UUID interno, independiente del folio
    operacion_id  TEXT NOT NULL REFERENCES operaciones(id),
    tipo          TEXT NOT NULL,             -- ORIGINAL | PROCESADO
    sha256        TEXT NOT NULL,
    tamano        INTEGER NOT NULL,
    paginas       INTEGER NOT NULL,
    ruta          TEXT NOT NULL,             -- relativa al directorio documental
    creado_en     TEXT NOT NULL,
    UNIQUE (operacion_id, tipo)
);

CREATE INDEX IF NOT EXISTS ix_documentos_sha256 ON documentos(sha256);

CREATE TABLE IF NOT EXISTS eventos (
    id            TEXT PRIMARY KEY,
    operacion_id  TEXT REFERENCES operaciones(id),
    usuario_id    TEXT,
    tipo          TEXT NOT NULL,
    detalle       TEXT,
    origen_ip     TEXT,
    creado_en     TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_eventos_operacion ON eventos(operacion_id, creado_en);

-- ------------------------------------------------------------------
-- Solicitudes capturadas en línea con el motor de formatos
-- ------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS solicitudes (
    id              TEXT PRIMARY KEY,
    folio           TEXT UNIQUE,             -- se asigna al sellar, es el folio de la solicitud
    formato_codigo  TEXT NOT NULL,           -- p. ej. DDT-FO-004
    formato_version TEXT NOT NULL,
    usuario_id      TEXT NOT NULL REFERENCES usuarios(id),   -- quien la captura (solicitante)
    estado          TEXT NOT NULL,           -- BORRADOR, EN_VALIDACION, COMPLETA
    datos           TEXT NOT NULL,           -- JSON con los campos del formato
    observaciones   TEXT,
    creado_en       TEXT NOT NULL,
    actualizado_en  TEXT NOT NULL,
    sellada_en      TEXT
);

CREATE INDEX IF NOT EXISTS ix_solicitudes_usuario ON solicitudes(usuario_id, creado_en);

CREATE TABLE IF NOT EXISTS validaciones (
    id              TEXT PRIMARY KEY,
    solicitud_id    TEXT NOT NULL REFERENCES solicitudes(id),
    numero          INTEGER NOT NULL,        -- orden en que se selló (1, 2, 3...)
    rol             TEXT NOT NULL,           -- SOLICITANTE, DESIGNADO, DDT
    usuario_id      TEXT NOT NULL REFERENCES usuarios(id),
    evidencia_nombre  TEXT NOT NULL,
    evidencia_usuario TEXT NOT NULL,
    fecha_sello     TEXT NOT NULL,
    cadena_digital  TEXT NOT NULL,
    firma_digital   TEXT NOT NULL UNIQUE,
    firma_llave_id  TEXT NOT NULL,
    hash_entrada    TEXT NOT NULL,           -- huella del PDF que se validó
    creado_en       TEXT NOT NULL,
    UNIQUE (solicitud_id, rol),
    UNIQUE (solicitud_id, usuario_id),
    UNIQUE (solicitud_id, numero)
);

CREATE TABLE IF NOT EXISTS solicitud_versiones (
    id              TEXT PRIMARY KEY,
    solicitud_id    TEXT NOT NULL REFERENCES solicitudes(id),
    version         INTEGER NOT NULL,        -- 0 = formato sin sellos, n = con n sellos
    sha256          TEXT NOT NULL,
    ruta            TEXT NOT NULL,
    paginas         INTEGER NOT NULL,
    creado_en       TEXT NOT NULL,
    UNIQUE (solicitud_id, version)
);

CREATE INDEX IF NOT EXISTS ix_versiones_sha256 ON solicitud_versiones(sha256);
