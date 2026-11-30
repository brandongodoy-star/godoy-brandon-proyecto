-- Deudas con fecha (para marcar los pagos retrasados) y proveedores con sus pedidos de producto nuevo.

ALTER TABLE ordenes_servicio ADD COLUMN fecha_listo TEXT;
-- Los trabajos que ya estaban listos o entregados: su deuda corre desde la fecha límite (o la de ingreso)
UPDATE ordenes_servicio SET fecha_listo = COALESCE(fecha_limite, fecha_ingreso)
WHERE estado IN ('listo', 'entregado');

-- Cuando un trabajo pasa a «listo» se anota la fecha: desde ahí corre la deuda del cliente
CREATE TRIGGER orden_lista AFTER UPDATE OF estado ON ordenes_servicio
WHEN NEW.estado = 'listo' AND OLD.estado <> 'listo'
BEGIN
    UPDATE ordenes_servicio SET fecha_listo = date('now', 'localtime') WHERE id = NEW.id;
END;

-- Proveedores (las «productoras») a los que se les piden productos nuevos
CREATE TABLE proveedores (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre    TEXT NOT NULL UNIQUE,
    contacto  TEXT,
    correo    TEXT,
    telefono  TEXT,
    direccion TEXT,
    productos TEXT,  -- qué vende
    activo    INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

-- Pedidos de producto nuevo: se piden → vienen en camino (en un camión) → la administración los recibe.
-- Cada pedido guarda su comprobante en PDF, con el camión que lo transportó.
CREATE TABLE pedidos (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    proveedor_id       INTEGER NOT NULL REFERENCES proveedores(id),
    estado             TEXT NOT NULL DEFAULT 'pedido' CHECK (estado IN ('pedido', 'en_camino', 'recibido')),
    notas              TEXT,
    creado_por         TEXT,
    fecha              TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    factura_proveedor  TEXT,  -- número de factura o guía que manda el proveedor
    camion_placa       TEXT,
    camion_descripcion TEXT,  -- marca, modelo y color del camión
    conductor          TEXT,
    empresa_transporte TEXT,
    fecha_envio        TEXT,
    fecha_estimada     TEXT,  -- cuándo debería llegar al taller
    recibido_por       TEXT,
    fecha_recibido     TEXT,
    pdf                BLOB
);

-- Productos de cada pedido. Si ya existe en el almacén se enlaza; si es nuevo, al recibirlo se crea.
CREATE TABLE detalle_pedido (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id      INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    repuesto_id    INTEGER REFERENCES repuestos(id) ON DELETE SET NULL,
    producto       TEXT NOT NULL,
    codigo         TEXT NOT NULL,  -- código del producto del proveedor
    tanda          TEXT,           -- lote de fabricación
    cantidad       INTEGER NOT NULL CHECK (cantidad > 0),
    costo_unitario REAL CHECK (costo_unitario IS NULL OR costo_unitario > 0),
    precio_venta   REAL CHECK (precio_venta IS NULL OR precio_venta > 0)  -- solo para productos nuevos
);

-- Producto que llegó dañado: se le avisa al proveedor con un reporte en PDF
CREATE TABLE danos_pedido (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id     INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    detalle_id    INTEGER NOT NULL REFERENCES detalle_pedido(id) ON DELETE CASCADE,
    cantidad      INTEGER NOT NULL CHECK (cantidad > 0),
    descripcion   TEXT NOT NULL,
    reportado_por TEXT,
    fecha         TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    pdf           BLOB
);

-- Proveedores y pedidos de ejemplo (el recibido no cambia el almacén: ya estaba contado)
INSERT INTO proveedores (nombre, contacto, correo, telefono, direccion, productos) VALUES
('Repuestos del Norte',         'Ana Castillo', 'ventas@repuestos-del-norte.example', '2550-1020', 'San Pedro Sula, bulevar del Norte',   'Filtros, aceites y lubricantes'),
('Distribuidora Frenos y Más',  'Luis Bonilla', 'pedidos@frenosymas.example',         '2233-4040', 'Tegucigalpa, Col. Kennedy, 3.ª calle', 'Frenos, suspensión y amortiguadores');

INSERT INTO pedidos (proveedor_id, estado, notas, creado_por, fecha, factura_proveedor, camion_placa, camion_descripcion,
                     conductor, empresa_transporte, fecha_envio, fecha_estimada, recibido_por, fecha_recibido) VALUES
(1, 'recibido', 'Pedido del mes de octubre', 'admin', '2026-10-10 09:00:00', 'FAC-88231', 'C 123456', 'Isuzu NPR blanco',
 'Mario Sosa', 'Transportes Rápidos', '2026-10-11 07:30:00', '2026-10-12', 'admin', '2026-10-12 10:15:00'),
(2, 'en_camino', 'Para los trabajos de suspensión de diciembre', 'recepcion', '2026-11-26 10:00:00', 'FM-5512', 'C 654321',
 'Hino 300 azul', 'Jorge Mejía', 'Flota de Frenos y Más', '2026-11-28 08:00:00', '2026-12-01', NULL, NULL);

INSERT INTO detalle_pedido (pedido_id, repuesto_id, producto, codigo, tanda, cantidad, costo_unitario) VALUES
(1, 1, 'Filtro de aceite',   'FIL-ACE-001', 'L-2026-10A', 20, 75.00),
(1, 2, 'Aceite de motor 1L', 'ACE-1L-20W', 'L-2026-09C', 48, 110.00),
(2, 3, 'Pastillas de freno', 'PAS-DEL-77',  'T-4410',     10, 420.00),
(2, 8, 'Amortiguador',       'AMO-TRA-15',  'T-4398',      6, 980.00);

PRAGMA user_version = 10;
