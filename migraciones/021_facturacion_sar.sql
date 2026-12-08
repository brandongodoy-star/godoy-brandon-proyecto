-- Facturación del SAR (CAI, número correlativo e ISV) y códigos de descuento de un solo uso
-- Facturación según el SAR: el talonario autorizado (CAI) con su rango y fecha límite de emisión
CREATE TABLE talonarios_sar (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    cai                TEXT NOT NULL UNIQUE CHECK (length(cai) = 37),
    establecimiento    TEXT NOT NULL DEFAULT '000' CHECK (length(establecimiento) = 3),
    punto_emision      TEXT NOT NULL DEFAULT '001' CHECK (length(punto_emision) = 3),
    tipo_documento     TEXT NOT NULL DEFAULT '01' CHECK (length(tipo_documento) = 2),
    rango_inicial      INTEGER NOT NULL CHECK (rango_inicial >= 1),
    rango_final        INTEGER NOT NULL CHECK (rango_final <= 99999999),
    siguiente          INTEGER NOT NULL,
    fecha_autorizacion TEXT NOT NULL,
    fecha_limite       TEXT NOT NULL,
    activo             INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    registrado_por     TEXT,
    fecha              TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    CHECK (rango_final >= rango_inicial),
    CHECK (siguiente BETWEEN rango_inicial AND rango_final + 1)
);

-- Cada pago, anticipo o venta lleva su factura con número correlativo del talonario y el ISV desglosado
CREATE TABLE facturas_sar (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    numero           TEXT NOT NULL UNIQUE,
    talonario_id     INTEGER NOT NULL REFERENCES talonarios_sar(id),
    pago_id          INTEGER UNIQUE REFERENCES pagos(id) ON DELETE SET NULL,
    venta_id         INTEGER UNIQUE REFERENCES ventas(id) ON DELETE SET NULL,
    orden_id         INTEGER REFERENCES ordenes_servicio(id) ON DELETE SET NULL,
    cliente_nombre   TEXT NOT NULL,
    cliente_rtn      TEXT CHECK (cliente_rtn IS NULL OR length(cliente_rtn) = 14),
    descripcion      TEXT NOT NULL,
    subtotal         REAL NOT NULL CHECK (subtotal > 0),
    descuento        REAL NOT NULL DEFAULT 0 CHECK (descuento >= 0),
    exento           REAL NOT NULL DEFAULT 0,
    gravado_15       REAL NOT NULL,
    isv_15           REAL NOT NULL,
    total            REAL NOT NULL CHECK (total > 0),
    codigo_descuento TEXT,
    anulada          INTEGER NOT NULL DEFAULT 0 CHECK (anulada IN (0, 1)),
    anulada_en       TEXT,
    motivo_anulacion TEXT,
    fecha            TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX idx_facturas_fecha ON facturas_sar(fecha);

-- Códigos de descuento: cada uno se canjea una sola vez
CREATE TABLE codigos_descuento (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo           TEXT NOT NULL UNIQUE,
    descripcion      TEXT,
    tipo             TEXT NOT NULL CHECK (tipo IN ('porcentaje', 'monto')),
    valor            REAL NOT NULL CHECK (valor > 0),
    vence            TEXT,
    creado_por       TEXT,
    creado_en        TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    usado_en         TEXT,
    usado_por        TEXT,
    orden_id         INTEGER REFERENCES ordenes_servicio(id) ON DELETE SET NULL,
    pago_id          INTEGER REFERENCES pagos(id) ON DELETE SET NULL,
    venta_id         INTEGER REFERENCES ventas(id) ON DELETE SET NULL,
    monto_descontado REAL,
    factura          TEXT,
    CHECK (tipo <> 'porcentaje' OR valor <= 100)
);
CREATE INDEX idx_codigos_orden ON codigos_descuento(orden_id);

-- Datos de ejemplo: un talonario vigente (cámbielo por el CAI real que autorice el SAR)
INSERT INTO talonarios_sar (cai, establecimiento, punto_emision, tipo_documento, rango_inicial, rango_final, siguiente,
                            fecha_autorizacion, fecha_limite, registrado_por)
VALUES ('3F7A1C-9B2E4D-6A8F0B-1C3D5E-7F9A2B-4C', '000', '001', '01', 1, 5000, 1, '2026-06-01', '2027-05-31', 'admin');

-- Los cobros que ya existían reciben su factura, en orden de fecha (precios con ISV incluido)
INSERT INTO facturas_sar (numero, talonario_id, pago_id, venta_id, orden_id, cliente_nombre, descripcion,
                          subtotal, gravado_15, isv_15, total, fecha)
SELECT printf('000-001-01-%08d', ROW_NUMBER() OVER (ORDER BY fecha, origen, id)), 1, pago_id, venta_id, orden_id,
       cliente, descripcion, total, ROUND(total / 1.15, 2), ROUND(total - ROUND(total / 1.15, 2), 2), total, fecha
FROM (
    SELECT 'a' AS origen, p.id, p.id AS pago_id, NULL AS venta_id, p.orden_id, p.fecha, p.monto AS total,
           COALESCE(NULLIF(TRIM(COALESCE(p.pagador_nombres, '') || ' ' || COALESCE(p.pagador_apellidos, '')), ''), 'Consumidor final') AS cliente,
           CASE p.tipo WHEN 'anticipo' THEN 'Anticipo' ELSE 'Pago' END || ' del servicio de taller · proyecto #' || p.orden_id AS descripcion
    FROM pagos p
    UNION ALL
    SELECT 'b', x.id, NULL, x.id, NULL, x.fecha, x.total,
           COALESCE(NULLIF(TRIM(COALESCE(x.pagador_nombres, '') || ' ' || COALESCE(x.pagador_apellidos, '')), ''), 'Consumidor final'),
           r.nombre
    FROM ventas x JOIN repuestos r ON r.id = x.repuesto_id
);
UPDATE talonarios_sar SET siguiente = (SELECT COUNT(*) FROM facturas_sar) + 1 WHERE id = 1;
-- Los PDF guardados se vuelven a generar con el formato del SAR la próxima vez que se pidan
UPDATE pagos SET factura = NULL;
UPDATE ventas SET factura = NULL;

-- Códigos de ejemplo
INSERT INTO codigos_descuento (codigo, descripcion, tipo, valor, vence, creado_por) VALUES
    ('BIENVENIDA10', 'Clientes nuevos: 10 % en su primer servicio', 'porcentaje', 10, '2027-06-30', 'admin'),
    ('CLIENTEFIEL15', 'Clientes frecuentes: 15 %', 'porcentaje', 15, '2027-12-31', 'admin'),
    ('NAVIDAD500', 'Promoción de Navidad: L 500 menos', 'monto', 500, '2026-12-31', 'admin'),
    ('ACEITE200', 'L 200 menos en repuestos o cambio de aceite', 'monto', 200, NULL, 'admin'),
    ('VERANO2026', 'Promoción de verano (ya venció)', 'porcentaje', 5, '2026-04-30', 'admin');

PRAGMA user_version = 21;
