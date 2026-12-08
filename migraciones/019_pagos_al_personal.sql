-- Planilla: lo que el taller le paga cada mes a cada empleado (mecánico o cuenta del personal).
-- Cada pago guarda cómo se calculó y su boleta en PDF.

CREATE TABLE pagos_personal (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    periodo          TEXT NOT NULL,  -- el mes que se paga (AAAA-MM)
    mecanico_id      INTEGER REFERENCES mecanicos(id) ON DELETE SET NULL,
    usuario_id       INTEGER REFERENCES usuarios(id) ON DELETE SET NULL,
    empleado         TEXT NOT NULL,
    puesto           TEXT NOT NULL,
    sueldo_base      REAL NOT NULL,
    comision         REAL NOT NULL DEFAULT 0,
    detalle_comision TEXT,
    bono             REAL NOT NULL DEFAULT 0 CHECK (bono >= 0),
    ihss             REAL NOT NULL DEFAULT 0,
    rap              REAL NOT NULL DEFAULT 0,
    total            REAL NOT NULL,
    metodo           TEXT NOT NULL CHECK (metodo IN ('efectivo', 'transferencia', 'cheque')),
    referencia       TEXT,
    nota             TEXT,
    pagado_por       TEXT,
    fecha            TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    pdf              BLOB
);
CREATE UNIQUE INDEX idx_pago_mecanico_mes ON pagos_personal(periodo, mecanico_id) WHERE mecanico_id IS NOT NULL;
CREATE UNIQUE INDEX idx_pago_usuario_mes ON pagos_personal(periodo, usuario_id) WHERE usuario_id IS NOT NULL;

PRAGMA user_version = 19;
