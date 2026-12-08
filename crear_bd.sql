PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS intentos_acceso;
DROP TABLE IF EXISTS pagos_personal;
DROP TABLE IF EXISTS recuperaciones;
DROP TABLE IF EXISTS mensajes_auxiliar;
DROP TABLE IF EXISTS avisos_auxiliar;
DROP TABLE IF EXISTS archivo_cobros;
DROP TABLE IF EXISTS cierres_caja;
DROP TABLE IF EXISTS danos_pedido;
DROP TABLE IF EXISTS detalle_pedido;
DROP TABLE IF EXISTS pedidos;
DROP TABLE IF EXISTS proveedores;
DROP TABLE IF EXISTS tareas;
DROP TABLE IF EXISTS movimientos;
DROP TABLE IF EXISTS ventas;
DROP TABLE IF EXISTS mensajes;
DROP TABLE IF EXISTS pagos;
DROP TABLE IF EXISTS peticiones;
DROP TABLE IF EXISTS notificaciones;
DROP TABLE IF EXISTS reportes;
DROP TABLE IF EXISTS equipo_orden;
DROP TABLE IF EXISTS movimientos_credito;
DROP TABLE IF EXISTS usuarios;
DROP TABLE IF EXISTS detalle_orden;
DROP TABLE IF EXISTS ordenes_servicio;
DROP TABLE IF EXISTS repuestos;
DROP TABLE IF EXISTS mecanicos;
DROP TABLE IF EXISTS talleres;
DROP TABLE IF EXISTS vehiculos;
DROP TABLE IF EXISTS clientes;

CREATE TABLE clientes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre    TEXT NOT NULL,
    telefono  TEXT NOT NULL,
    direccion TEXT
);

CREATE TABLE vehiculos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    placa      TEXT NOT NULL UNIQUE,
    marca      TEXT NOT NULL,
    modelo     TEXT NOT NULL,
    anio       INTEGER NOT NULL CHECK (anio BETWEEN 1950 AND 2100),
    cliente_id INTEGER NOT NULL,
    categoria  TEXT NOT NULL DEFAULT 'estandar' CHECK (categoria IN ('estandar', 'premium', 'lujo')),
    transmision TEXT NOT NULL DEFAULT 'mecanica'
                CHECK (transmision IN ('mecanica', 'automatica', 'semiautomatica', 'electrica', 'hibrida')),
    FOREIGN KEY (cliente_id) REFERENCES clientes(id)
);

-- Talleres. Los del edificio están en el mismo lugar; los de afuera (rectificadoras, pintura…)
-- tienen su dirección. Cada mecánico trabaja en uno; ahí le llevan las piezas y los vehículos.
CREATE TABLE talleres (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre    TEXT NOT NULL UNIQUE,
    ubicacion TEXT NOT NULL DEFAULT 'edificio' CHECK (ubicacion IN ('edificio', 'externo')),
    direccion TEXT,  -- solo los talleres de afuera; los del edificio están todos en el mismo lugar
    telefono  TEXT,
    encargado TEXT,
    horario   TEXT,
    capacidad INTEGER CHECK (capacidad IS NULL OR capacidad > 0),  -- vehículos que caben a la vez
    activo    INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

CREATE TABLE mecanicos (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre             TEXT NOT NULL,
    especialidad       TEXT,
    activo             INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    telefono           TEXT,
    correo             TEXT,
    fecha_contratacion TEXT,
    creditos           INTEGER NOT NULL DEFAULT 0 CHECK (creditos >= 0),
    taller_id          INTEGER REFERENCES talleres(id),
    -- 1 = solo ayudante: entra al equipo de un líder pero nunca dirige un proyecto
    solo_ayudante      INTEGER NOT NULL DEFAULT 0 CHECK (solo_ayudante IN (0, 1))
);

CREATE TABLE repuestos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre     TEXT NOT NULL,
    precio     REAL NOT NULL CHECK (precio > 0),
    existencia INTEGER NOT NULL DEFAULT 0 CHECK (existencia >= 0),
    codigo     TEXT,  -- código del producto (el del proveedor o uno del taller, REP-0001…)
    costo      REAL CHECK (costo IS NULL OR costo > 0),  -- lo que cobra el proveedor por unidad
    tanda      TEXT   -- tanda (lote) que maneja el proveedor
);
CREATE UNIQUE INDEX idx_repuestos_codigo ON repuestos(codigo);
-- Los productos nuevos del almacén reciben su código solos
CREATE TRIGGER codigo_repuesto AFTER INSERT ON repuestos WHEN NEW.codigo IS NULL
BEGIN
    UPDATE repuestos SET codigo = printf('REP-%04d', NEW.id) WHERE id = NEW.id;
END;

CREATE TABLE ordenes_servicio (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    vehiculo_id   INTEGER NOT NULL,
    mecanico_id   INTEGER NOT NULL,
    fecha_ingreso TEXT NOT NULL,
    diagnostico   TEXT,
    estado        TEXT NOT NULL DEFAULT 'recibido'
                  CHECK (estado IN ('recibido', 'en reparacion', 'listo', 'entregado')),
    mano_obra     REAL NOT NULL DEFAULT 0 CHECK (mano_obra >= 0),
    calificacion  TEXT CHECK (calificacion IN ('excelente', 'bien', 'con problemas', 'rehacer')),
    indicaciones  TEXT,  -- lo que pidió o avisó el cliente; los mecánicos también lo ven
    fecha_limite  TEXT,  -- cuándo quiere el cliente su vehículo; NULL si no lo especificó
    fecha_listo   TEXT,  -- cuándo quedó listo: desde ahí se cuenta el retraso del pago
    fecha_entrega TEXT,  -- cuándo se entregó: pasada esa semana el proyecto va al historial
    FOREIGN KEY (vehiculo_id) REFERENCES vehiculos(id),
    FOREIGN KEY (mecanico_id) REFERENCES mecanicos(id)
);

-- Cuando un trabajo pasa a «listo» se anota la fecha: desde ahí corre la deuda del cliente
CREATE TRIGGER orden_lista AFTER UPDATE OF estado ON ordenes_servicio
WHEN NEW.estado = 'listo' AND OLD.estado <> 'listo'
BEGIN
    UPDATE ordenes_servicio SET fecha_listo = date('now', 'localtime') WHERE id = NEW.id;
END;

-- Al entregarlo se anota el día: el tablero muestra los entregados de la semana
CREATE TRIGGER orden_entregada AFTER UPDATE OF estado ON ordenes_servicio
WHEN NEW.estado = 'entregado' AND OLD.estado <> 'entregado'
BEGIN
    UPDATE ordenes_servicio SET fecha_entrega = date('now', 'localtime') WHERE id = NEW.id;
END;

CREATE TABLE detalle_orden (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    orden_id    INTEGER NOT NULL,
    repuesto_id INTEGER NOT NULL,
    cantidad    INTEGER NOT NULL CHECK (cantidad > 0),
    FOREIGN KEY (orden_id) REFERENCES ordenes_servicio(id),
    FOREIGN KEY (repuesto_id) REFERENCES repuestos(id)
);

-- Las cuentas las crea la empresa. Una cuenta de mecánico se vincula con su ficha de mecánico.
CREATE TABLE usuarios (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    rol           TEXT NOT NULL CHECK (rol IN ('administrador', 'recepcion', 'mecanico', 'auxiliar')),
    nombre        TEXT,
    mecanico_id   INTEGER REFERENCES mecanicos(id),
    correo        TEXT  -- para recuperar la contraseña; en las de mecánico, si falta, se usa el de su ficha
);
CREATE UNIQUE INDEX idx_usuarios_mecanico ON usuarios(mecanico_id);

-- Códigos para recuperar la contraseña: llegan al correo de la cuenta y se guardan cifrados
CREATE TABLE recuperaciones (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id  INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    codigo_hash TEXT NOT NULL,
    expira      TEXT NOT NULL,
    intentos    INTEGER NOT NULL DEFAULT 0,
    usada       INTEGER NOT NULL DEFAULT 0 CHECK (usada IN (0, 1)),
    creada      TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX idx_recuperaciones_usuario ON recuperaciones(usuario_id);

-- Cada vez que los créditos de un mecánico suben o bajan queda una línea aquí
CREATE TABLE movimientos_credito (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    mecanico_id INTEGER NOT NULL REFERENCES mecanicos(id),
    orden_id    INTEGER REFERENCES ordenes_servicio(id) ON DELETE SET NULL,
    puntos      INTEGER NOT NULL,
    motivo      TEXT NOT NULL,
    fecha       TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- Avisos que los mecánicos envían a recepción
CREATE TABLE notificaciones (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo        TEXT NOT NULL CHECK (tipo IN ('listo', 'avance', 'reporte')),
    mensaje     TEXT NOT NULL,
    orden_id    INTEGER REFERENCES ordenes_servicio(id) ON DELETE SET NULL,
    mecanico_id INTEGER REFERENCES mecanicos(id),
    leida       INTEGER NOT NULL DEFAULT 0 CHECK (leida IN (0, 1)),
    fecha       TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- Informes de los mecánicos sobre el equipo, los repuestos o la seguridad del taller.
-- «desempeno» es el reporte del líder de un trabajo sobre un miembro de su equipo (sobre_mecanico_id).
CREATE TABLE reportes (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    mecanico_id       INTEGER NOT NULL REFERENCES mecanicos(id),
    orden_id          INTEGER REFERENCES ordenes_servicio(id) ON DELETE SET NULL,
    tipo              TEXT NOT NULL CHECK (tipo IN ('equipo', 'repuestos', 'seguridad', 'otro', 'desempeno')),
    titulo            TEXT NOT NULL,
    descripcion       TEXT NOT NULL,
    estado            TEXT NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto', 'resuelto')),
    fecha             TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    sobre_mecanico_id INTEGER REFERENCES mecanicos(id),
    penalizacion      INTEGER,  -- créditos que recepción le bajó al reportado al resolverlo
    comentario        TEXT,     -- lo que recepción respondió al resolverlo
    pdf               BLOB      -- copia en PDF que se guarda al enviar el reporte
);

-- Mensajería entre recepción y los mecánicos. mecanico_id es el mecánico de la conversación;
-- «direccion» dice quién lo envió: recepción al mecánico o el mecánico a recepción.
CREATE TABLE mensajes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    mecanico_id INTEGER NOT NULL REFERENCES mecanicos(id),
    remitente   TEXT NOT NULL,
    asunto      TEXT NOT NULL,
    texto       TEXT NOT NULL,
    orden_id    INTEGER REFERENCES ordenes_servicio(id) ON DELETE SET NULL,
    leido       INTEGER NOT NULL DEFAULT 0 CHECK (leido IN (0, 1)),
    fecha       TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    direccion   TEXT NOT NULL DEFAULT 'a_mecanico' CHECK (direccion IN ('a_mecanico', 'a_recepcion')),
    peticion_id INTEGER REFERENCES peticiones(id) ON DELETE SET NULL  -- aviso de «producto enviado»
);

-- Equipo de cada orden: el líder es ordenes_servicio.mecanico_id y aquí van los demás.
-- El líder asigna la tarea de cada miembro y califica su trabajo.
CREATE TABLE equipo_orden (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    orden_id     INTEGER NOT NULL REFERENCES ordenes_servicio(id) ON DELETE CASCADE,
    mecanico_id  INTEGER NOT NULL REFERENCES mecanicos(id),
    tarea        TEXT,
    calificacion TEXT CHECK (calificacion IN ('excelente', 'bien', 'con problemas', 'rehacer')),
    UNIQUE (orden_id, mecanico_id)
);

-- Pagos del cliente por cada proyecto. Puede pagar en partes; un «anticipo» se paga antes de que
-- el trabajo esté listo. De la tarjeta solo se guardan la marca y los últimos 4 dígitos, nunca el número.
CREATE TABLE pagos (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    orden_id          INTEGER NOT NULL REFERENCES ordenes_servicio(id),
    monto             REAL NOT NULL CHECK (monto > 0),
    metodo            TEXT NOT NULL CHECK (metodo IN ('efectivo', 'tarjeta', 'transferencia')),
    referencia        TEXT,
    registrado_por    TEXT,
    fecha             TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    tipo              TEXT NOT NULL DEFAULT 'pago' CHECK (tipo IN ('pago', 'anticipo')),
    pagador_nombres   TEXT,
    pagador_apellidos TEXT,
    pagador_identidad TEXT,
    pagador_correo    TEXT,
    tarjeta_marca     TEXT,
    tarjeta_ultimos4  TEXT,
    tarjeta_titular   TEXT,
    autorizacion      TEXT,
    banco             TEXT,
    pdf               BLOB,  -- comprobante de los cobros anteriores a la factura
    factura           BLOB   -- factura en PDF que se guarda al registrar el pago
);

-- Venta de un repuesto suelto (producto individual), sin proyecto de taller
CREATE TABLE ventas (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    repuesto_id       INTEGER NOT NULL REFERENCES repuestos(id),
    cantidad          INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unitario   REAL NOT NULL CHECK (precio_unitario > 0),
    total             REAL NOT NULL CHECK (total > 0),
    metodo            TEXT NOT NULL CHECK (metodo IN ('efectivo', 'tarjeta', 'transferencia')),
    referencia        TEXT,
    pagador_nombres   TEXT NOT NULL,
    pagador_apellidos TEXT NOT NULL,
    pagador_identidad TEXT NOT NULL,
    pagador_correo    TEXT,
    tarjeta_marca     TEXT,
    tarjeta_ultimos4  TEXT,
    tarjeta_titular   TEXT,
    autorizacion      TEXT,
    banco             TEXT,
    registrado_por    TEXT,
    fecha             TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    pdf               BLOB,  -- comprobante de las ventas anteriores a la factura
    factura           BLOB   -- factura en PDF de la venta
);

-- Historial de movimientos: pagos, ventas, solicitudes aceptadas y repuestos usados o devueltos
CREATE TABLE movimientos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo        TEXT NOT NULL CHECK (tipo IN ('pago', 'anticipo', 'pago_anulado', 'venta',
                                              'solicitud_aceptada', 'repuesto_usado', 'repuesto_devuelto')),
    descripcion TEXT NOT NULL,
    monto       REAL,
    cantidad    INTEGER,
    repuesto_id INTEGER REFERENCES repuestos(id) ON DELETE SET NULL,
    orden_id    INTEGER REFERENCES ordenes_servicio(id) ON DELETE SET NULL,
    usuario     TEXT,
    fecha       TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    pago_id     INTEGER REFERENCES pagos(id) ON DELETE SET NULL,  -- para abrir su comprobante
    venta_id    INTEGER REFERENCES ventas(id) ON DELETE SET NULL
);

-- Materiales que los mecánicos piden al almacén; recepción los envía o los rechaza
CREATE TABLE peticiones (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    orden_id        INTEGER NOT NULL REFERENCES ordenes_servicio(id) ON DELETE CASCADE,
    mecanico_id     INTEGER NOT NULL REFERENCES mecanicos(id),
    repuesto_id     INTEGER NOT NULL REFERENCES repuestos(id),
    cantidad        INTEGER NOT NULL CHECK (cantidad > 0),
    motivo          TEXT,
    estado          TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'enviada', 'rechazada')),
    respuesta       TEXT,
    fecha           TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    fecha_respuesta TEXT,
    recibida_en     TEXT  -- cuándo el mecánico confirmó que le llegó el material
);

-- Tareas de los auxiliares de operaciones y traslado: llevar piezas a los talleres, recibir
-- producto nuevo del proveedor y traer o llevar vehículos. Recepción las asigna (o quedan para
-- cualquier auxiliar); el auxiliar las acepta y las marca como realizadas.
CREATE TABLE tareas (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo         TEXT NOT NULL CHECK (tipo IN ('entregar_pieza', 'recibir_producto', 'traer_vehiculo',
                                               'llevar_vehiculo', 'otro')),
    titulo       TEXT NOT NULL,
    detalle      TEXT,
    taller_id    INTEGER REFERENCES talleres(id) ON DELETE SET NULL,
    orden_id     INTEGER REFERENCES ordenes_servicio(id) ON DELETE SET NULL,
    vehiculo_id  INTEGER REFERENCES vehiculos(id) ON DELETE SET NULL,
    repuesto_id  INTEGER REFERENCES repuestos(id) ON DELETE SET NULL,
    cantidad     INTEGER CHECK (cantidad IS NULL OR cantidad > 0),
    peticion_id  INTEGER REFERENCES peticiones(id) ON DELETE SET NULL,
    asignado_a   INTEGER REFERENCES usuarios(id) ON DELETE SET NULL,
    estado       TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'aceptada', 'realizada')),
    creada_por   TEXT,
    nota         TEXT,  -- lo que anotó el auxiliar al terminar
    fecha        TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    aceptada_en  TEXT,
    realizada_en TEXT
);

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
    pdf                BLOB,
    factura_en         TEXT,  -- cuándo se registró la factura del proveedor: desde ahí la tanda y el costo no cambian
    pagado_por         TEXT,
    fecha_pago         TEXT,
    metodo_pago        TEXT CHECK (metodo_pago IS NULL OR metodo_pago IN ('efectivo', 'tarjeta', 'transferencia')),
    comprobante_pago   BLOB   -- comprobante del pago, para la firma de quien hizo el pedido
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

-- Cierre de caja: al final del día se cuadra lo cobrado (por forma de pago) con el efectivo contado
CREATE TABLE cierres_caja (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha            TEXT NOT NULL UNIQUE,  -- el día que se cierra (AAAA-MM-DD)
    cobros           INTEGER NOT NULL,
    total            REAL NOT NULL,
    efectivo         REAL NOT NULL,
    tarjeta          REAL NOT NULL,
    transferencia    REAL NOT NULL,
    efectivo_contado REAL NOT NULL CHECK (efectivo_contado >= 0),
    diferencia       REAL NOT NULL,  -- contado menos esperado: negativo si falta dinero
    notas            TEXT,
    cerrado_por      TEXT,
    cerrado_en       TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    pdf              BLOB
);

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

-- Reportes y avisos que los ayudantes (auxiliares) mandan a la administración
CREATE TABLE avisos_auxiliar (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id  INTEGER REFERENCES usuarios(id) ON DELETE SET NULL,
    autor       TEXT NOT NULL,
    tipo        TEXT NOT NULL CHECK (tipo IN ('reporte', 'aviso')),
    titulo      TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    tarea_id    INTEGER REFERENCES tareas(id) ON DELETE SET NULL,
    pedido_id   INTEGER REFERENCES pedidos(id) ON DELETE SET NULL,
    estado      TEXT NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto', 'visto')),
    fecha       TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- Mensajería entre recepción y los ayudantes (la de los mecánicos está en «mensajes»)
CREATE TABLE mensajes_auxiliar (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    remitente  TEXT NOT NULL,
    direccion  TEXT NOT NULL CHECK (direccion IN ('a_auxiliar', 'a_recepcion')),
    asunto     TEXT NOT NULL,
    texto      TEXT NOT NULL,
    tarea_id   INTEGER REFERENCES tareas(id) ON DELETE SET NULL,
    leido      INTEGER NOT NULL DEFAULT 0 CHECK (leido IN (0, 1)),
    fecha      TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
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


INSERT INTO clientes (nombre, telefono, direccion) VALUES
('Carlos Mejía',    '9988-1122', 'Barrio Abajo, Comayagua'),
('Ana Rivera',      '9876-3344', 'Col. Las Colinas'),
('Luis Martínez',   '9765-4455', 'Barrio Arriba'),
('María Pineda',    '3344-5566', 'Col. Esperanza'),
('José Hernández',  '8899-6677', 'Col. Jardines'),
('Sofía Reyes',     '9911-7788', 'Barrio San Sebastián'),
('Pedro Alvarado',  '3322-8899', 'Col. Valle de Ángeles'),
('Karla Medina',    '9433-1010', 'Barrio El Centro'),
('Roberto Flores',  '8765-2020', 'Col. Los Pinos'),
('Elena Castro',    '9234-3030', 'La Libertad');

INSERT INTO vehiculos (placa, marca, modelo, anio, cliente_id, categoria) VALUES
('HAB-1234', 'Toyota',        'Hilux',    2018, 1,  'premium'),
('PCA-5678', 'Honda',         'Civic',    2015, 2,  'estandar'),
('HBC-9012', 'Nissan',        'Frontier', 2020, 3,  'premium'),
('HCD-3456', 'Toyota',        'Corolla',  2012, 4,  'estandar'),
('HDE-7890', 'Mazda',         'CX-5',     2019, 5,  'premium'),
('HEF-2345', 'Hyundai',       'Elantra',  2017, 6,  'estandar'),
('HFG-6789', 'Kia',           'Sportage', 2021, 7,  'premium'),
('HGH-1357', 'Ford',          'Ranger',   2016, 8,  'estandar'),
('HHI-2468', 'Chevrolet',     'Spark',    2014, 9,  'estandar'),
('HIJ-3579', 'Mitsubishi',    'L200',     2013, 10, 'estandar'),
('HKL-4821', 'BMW',           'X5',       2022, 3,  'lujo'),
('HLM-9036', 'Mercedes-Benz', 'Clase C',  2021, 6,  'lujo');

-- Los tres primeros están en el edificio; el último es un taller de afuera
INSERT INTO talleres (nombre, telefono, encargado, horario, capacidad) VALUES
('Taller Central',                 '2232-1100', 'Marvin Cruz', 'Lunes a sábado, 7:00 a. m. a 5:00 p. m.', 8),
('Taller Norte',                   '2245-3300', 'Denis Soto',  'Lunes a viernes, 8:00 a. m. a 5:00 p. m.', 5),
('Taller de Carrocería y Pintura', '2238-7700', 'Wilmer Paz',  'Lunes a viernes, 7:30 a. m. a 4:30 p. m.', 4);
INSERT INTO talleres (nombre, ubicacion, direccion, telefono, encargado, horario) VALUES
('Rectificadora El Pistón', 'externo', 'Col. Miraflores, bulevar Suyapa, frente al parque', '2231-4455', 'Óscar Medina',
 'Lunes a viernes, 8:00 a. m. a 5:00 p. m.');

INSERT INTO mecanicos (nombre, especialidad, activo, telefono, correo, fecha_contratacion, creditos, taller_id) VALUES
('Marvin Cruz',   'Motor',               1, '9811-2201', 'marvin.cruz@taller.hn',   '2018-03-12', 320, 1),
('Oscar Lagos',   'Frenos y suspensión', 1, '9822-3302', 'oscar.lagos@taller.hn',   '2021-07-01', 80,  1),
('Denis Soto',    'Electricidad',        1, '9833-4403', 'denis.soto@taller.hn',    '2020-01-15', 150, 2),
('Wilmer Paz',    'Transmisión',         1, '9844-5504', 'wilmer.paz@taller.hn',    '2022-05-09', 120, 3),
('Hugo Banegas',  'Mecánica general',    0, '9855-6605', 'hugo.banegas@taller.hn',  '2016-11-20', 30,  2),
-- Libres (sin proyecto activo), uno de cada nivel, para poder armar proyectos nuevos
('Kevin Rivera',  'Mecánica general',    1, '9866-7706', 'kevin.rivera@taller.hn',  '2025-02-03', 40,  1),
('Josué Martínez','Suspensión',          1, '9877-8807', 'josue.martinez@taller.hn','2021-09-13', 140, 2),
('Ramón Pineda',  'Motor y diagnóstico', 1, '9888-9908', 'ramon.pineda@taller.hn',  '2014-06-30', 270, 1);

-- Ayudantes: solo acompañan al líder de un proyecto, nunca lo dirigen
INSERT INTO mecanicos (nombre, especialidad, activo, telefono, correo, fecha_contratacion, creditos, taller_id, solo_ayudante) VALUES
('Luis Mejía',    'Ayudante general',    1, '9899-1009', 'luis.mejia@taller.hn',    '2026-01-12', 0,   1, 1),
('Andrea Castro', 'Ayudante de pintura', 1, '9810-2110', 'andrea.castro@taller.hn', '2025-08-04', 0,   2, 1);

INSERT INTO repuestos (nombre, precio, existencia, codigo, costo, tanda) VALUES
('Filtro de aceite',      120.00, 40,  'FIL-ACE-001', 75.00,   'L-2026-10A'),
('Aceite de motor 1L',    180.00, 100, 'ACE-1L-20W',  110.00,  'L-2026-09C'),
('Pastillas de freno',    650.00, 20,  'PAS-DEL-77',  420.00,  'T-4410'),
('Bujía',                  95.00, 60,  'BUJ-IRI-04',  55.00,   'T-4304'),
('Batería 12V',          2200.00, 8,   'BAT-12V-60',  1450.00, 'T-4305'),
('Filtro de aire',        250.00, 30,  'FIL-AIR-09',  150.00,  'T-4306'),
('Banda de distribución', 900.00, 12,  'BAN-DIS-21',  560.00,  'T-4307'),
('Amortiguador',         1500.00, 10,  'AMO-TRA-15',  980.00,  'T-4398'),
('Bomba de agua',        1200.00, 6,   'BOM-AGU-11',  760.00,  'T-4309'),
('Faja serpentina',       450.00, 15,  'FAJ-SER-06',  270.00,  'T-4310');

INSERT INTO ordenes_servicio (vehiculo_id, mecanico_id, fecha_ingreso, diagnostico, estado, mano_obra, calificacion) VALUES
(1,  1, '2026-10-01', 'Cambio de aceite y filtros',   'entregado',     300.00,  'excelente'),
(2,  2, '2026-10-03', 'Frenos desgastados',           'entregado',     500.00,  'bien'),
(3,  3, '2026-10-05', 'Batería descargada',           'listo',         200.00,  NULL),
(4,  1, '2026-10-08', 'Falla en bujías',              'en reparacion', 400.00,  NULL),
(5,  4, '2026-10-10', 'Ruido en la transmisión',      'en reparacion', 1200.00, NULL),
(6,  2, '2026-10-12', 'Amortiguadores débiles',       'recibido',      800.00,  NULL),
(7,  1, '2026-10-15', 'Cambio de banda',              'recibido',      700.00,  NULL),
(8,  3, '2026-10-18', 'Revisión eléctrica',           'listo',         350.00,  NULL),
(9,  2, '2026-10-20', 'Cambio de pastillas',          'entregado',     450.00,  'excelente'),
(10, 4, '2026-10-22', 'Sobrecalentamiento del motor', 'recibido',      600.00,  NULL),
(11, 1, '2026-10-24', 'Revisión de los 40,000 km',    'recibido',      2500.00, NULL);

INSERT INTO detalle_orden (orden_id, repuesto_id, cantidad) VALUES
(1, 1, 1), (1, 2, 4),
(2, 3, 1),
(3, 5, 1),
(4, 4, 4),
(5, 10, 1),
(6, 8, 2),
(7, 7, 1),
(8, 4, 2),
(9, 3, 1),
(10, 9, 1), (10, 2, 2);

-- El historial explica los créditos de cada mecánico (la suma da su total)
INSERT INTO movimientos_credito (mecanico_id, orden_id, puntos, motivo, fecha) VALUES
(1, NULL, 290, 'Créditos por experiencia previa', '2026-09-30 08:00:00'),
(2, NULL, 50,  'Créditos por experiencia previa', '2026-09-30 08:00:00'),
(3, NULL, 150, 'Créditos por experiencia previa', '2026-09-30 08:00:00'),
(4, NULL, 120, 'Créditos por experiencia previa', '2026-09-30 08:00:00'),
(5, NULL, 30,  'Créditos por experiencia previa', '2026-09-30 08:00:00'),
(6, NULL, 40,  'Créditos por experiencia previa', '2026-09-30 08:00:00'),
(7, NULL, 140, 'Créditos por experiencia previa', '2026-09-30 08:00:00'),
(8, NULL, 270, 'Créditos por experiencia previa', '2026-09-30 08:00:00'),
(1, 1,    30,  'Orden #1 calificada «excelente» (auto premium)', '2026-10-02 16:30:00'),
(2, 2,    10,  'Orden #2 calificada «bien» (auto estándar)',     '2026-10-04 11:15:00'),
(2, 9,    20,  'Orden #9 calificada «excelente» (auto estándar)', '2026-10-21 15:45:00');

INSERT INTO equipo_orden (orden_id, mecanico_id, tarea) VALUES
(5,  2, 'Revisar soportes y suspensión trasera'),
(7,  3, 'Revisar el sistema eléctrico del arranque'),
(11, 4, 'Cambio de aceite de la transmisión'),
(11, 2, NULL);

UPDATE ordenes_servicio SET indicaciones = 'Llamar antes de cambiar piezas caras' WHERE id = 5;
UPDATE ordenes_servicio SET indicaciones = 'El cliente necesita el carro el viernes' WHERE id = 11;

-- Fechas límite de entrega que dieron los clientes (las demás quedaron «No especificó»)
UPDATE ordenes_servicio SET fecha_limite = '2026-10-07' WHERE id = 3;
UPDATE ordenes_servicio SET fecha_limite = '2026-10-15' WHERE id = 4;
UPDATE ordenes_servicio SET fecha_limite = '2026-11-20' WHERE id = 5;
UPDATE ordenes_servicio SET fecha_limite = '2026-11-18' WHERE id = 7;
UPDATE ordenes_servicio SET fecha_limite = '2026-12-05' WHERE id = 10;
UPDATE ordenes_servicio SET fecha_limite = '2026-11-14' WHERE id = 11;

-- Pagos: las entregadas están pagadas y la orden 3 tiene un anticipo
INSERT INTO pagos (orden_id, monto, metodo, referencia, registrado_por, fecha, tipo,
                   pagador_nombres, pagador_apellidos, pagador_identidad, pagador_correo,
                   tarjeta_marca, tarjeta_ultimos4, tarjeta_titular, autorizacion, banco) VALUES
(1, 1140.00, 'efectivo',      NULL,       'recepcion', '2026-10-02 16:30:00', 'pago',
 'Carlos', 'Mejía', '0301-1985-00123', 'carlos.mejia@correo.hn', NULL, NULL, NULL, NULL, NULL),
(2, 1150.00, 'tarjeta',       NULL,       'recepcion', '2026-10-04 11:15:00', 'pago',
 'Ana', 'Rivera', '0801-1992-04567', NULL, 'Visa', '4821', 'Ana Rivera', '458712', NULL),
(9, 1100.00, 'transferencia', 'TRF-2087', 'recepcion', '2026-10-21 15:45:00', 'pago',
 'Roberto', 'Flores', '0801-1979-07788', 'rflores@correo.hn', NULL, NULL, NULL, NULL, 'BAC Credomatic'),
(3, 1000.00, 'efectivo',      NULL,       'recepcion', '2026-10-05 09:10:00', 'anticipo',
 'Luis', 'Martínez', '0318-1990-02211', NULL, NULL, NULL, NULL, NULL, NULL);

INSERT INTO peticiones (orden_id, mecanico_id, repuesto_id, cantidad, motivo, fecha) VALUES
(5, 2, 8, 2, 'Los amortiguadores traseros también están vencidos', '2026-10-11 10:20:00');

INSERT INTO mensajes (mecanico_id, remitente, asunto, texto, orden_id, fecha) VALUES
(1, 'Recepción', 'Cliente del BMW', 'El dueño del BMW X5 pasa el viernes a las 4 p. m. Por favor dejarlo listo antes.', 11, '2026-10-24 09:00:00');

-- El historial de movimientos arranca con lo que ya pasó (igual que en migraciones/006)
INSERT INTO movimientos (tipo, descripcion, monto, orden_id, usuario, fecha, pago_id)
SELECT tipo, CASE tipo WHEN 'anticipo' THEN 'Anticipo' ELSE 'Pago' END || ' del proyecto #' || orden_id,
       monto, orden_id, registrado_por, fecha, id
FROM pagos;

INSERT INTO movimientos (tipo, descripcion, cantidad, repuesto_id, orden_id, fecha)
SELECT 'repuesto_usado', r.nombre || ' × ' || d.cantidad || ' en el proyecto #' || d.orden_id,
       d.cantidad, d.repuesto_id, d.orden_id, o.fecha_ingreso || ' 08:00:00'
FROM detalle_orden d JOIN repuestos r ON r.id = d.repuesto_id JOIN ordenes_servicio o ON o.id = d.orden_id;

-- Clase de auto: mecánico (de cambios), automático, semiautomático, eléctrico o híbrido.
-- La gama (baja, media o de lujo) la recalcula database.py al arrancar.
UPDATE vehiculos SET transmision = 'automatica' WHERE placa IN ('HKL-4821', 'HDE-7890', 'HAB-1234', 'HFG-6789');
UPDATE vehiculos SET transmision = 'hibrida' WHERE placa = 'HBC-9012';
UPDATE vehiculos SET transmision = 'semiautomatica' WHERE placa = 'HEF-2345';
UPDATE vehiculos SET transmision = 'electrica' WHERE placa = 'HHI-2468';

-- Un aviso de un ayudante y un mensaje de recepción para él (la cuenta «auxiliar» se crea al arrancar)
INSERT INTO avisos_auxiliar (autor, tipo, titulo, descripcion, fecha) VALUES
('Auxiliar de Operaciones', 'aviso', 'Montacargas sin batería', 'El montacargas de la bodega no arranca; las cajas grandes se movieron a mano.', '2026-11-27 16:20:00');

-- Fecha en que quedaron listos los trabajos de ejemplo que ya terminaron
UPDATE ordenes_servicio SET fecha_listo = '2026-10-02' WHERE id = 1;
UPDATE ordenes_servicio SET fecha_listo = '2026-10-04' WHERE id = 2;
UPDATE ordenes_servicio SET fecha_listo = '2026-10-07' WHERE id = 3;
UPDATE ordenes_servicio SET fecha_listo = '2026-10-21' WHERE id = 8;
UPDATE ordenes_servicio SET fecha_listo = '2026-10-21' WHERE id = 9;
UPDATE ordenes_servicio SET fecha_entrega = COALESCE(fecha_listo, fecha_ingreso) WHERE estado = 'entregado';

-- Proveedores y pedidos de ejemplo: uno ya recibido y otro en camino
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
-- Los dos ya traen la factura del proveedor; el de octubre ya se pagó
UPDATE pedidos SET factura_en = fecha_envio;
UPDATE pedidos SET pagado_por = 'admin', fecha_pago = '2026-10-12 11:00:00', metodo_pago = 'transferencia' WHERE id = 1;

-- Tareas de traslado de ejemplo para los auxiliares
INSERT INTO tareas (tipo, titulo, detalle, taller_id, orden_id, vehiculo_id, creada_por, fecha) VALUES
('traer_vehiculo', 'Traer HFG-6789 (Kia Sportage) al Taller Central',
 'El cliente lo deja en su casa en Col. Jardines; llamar antes al 3322-8899.', 1, 7, 7, 'recepcion', '2026-10-15 08:30:00');
INSERT INTO tareas (tipo, titulo, detalle, repuesto_id, cantidad, creada_por, fecha) VALUES
('recibir_producto', 'Recibir Filtro de aceite × 10 del proveedor',
 'Lo trae Repuestos del Norte; revisar que vengan sellados.', 1, 10, 'recepcion', '2026-10-20 09:00:00');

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

-- Inicios de sesión fallidos: con muchos seguidos la cuenta (o la dirección) se bloquea unos minutos
CREATE TABLE intentos_acceso (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    ip       TEXT NOT NULL,
    fecha    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX idx_intentos_usuario ON intentos_acceso(username, fecha);
CREATE INDEX idx_intentos_ip ON intentos_acceso(ip, fecha);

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
