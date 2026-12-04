-- Factura en PDF de cada cobro, y archivo de los cobros por mes y por año.

-- Los comprobantes que ya se habían entregado se conservan en «pdf»; la factura se guarda aparte
ALTER TABLE pagos ADD COLUMN factura BLOB;
ALTER TABLE ventas ADD COLUMN factura BLOB;

-- Archivo de cobros: al terminar cada mes se guarda solo, y al terminar diciembre se guarda el año completo
CREATE TABLE archivo_cobros (
    periodo       TEXT PRIMARY KEY,  -- el mes («2026-11») o el año («2026»)
    cobros        INTEGER NOT NULL,
    total         REAL NOT NULL,
    efectivo      REAL NOT NULL,
    tarjeta       REAL NOT NULL,
    transferencia REAL NOT NULL,
    pdf           BLOB NOT NULL,     -- listado de todos los cobros del período
    excel         BLOB NOT NULL,
    archivado_en  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

PRAGMA user_version = 12;
