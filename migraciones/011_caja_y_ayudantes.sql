-- Tipo de auto, cierre de caja, y reportes, avisos y mensajes de los ayudantes.

ALTER TABLE vehiculos ADD COLUMN transmision TEXT NOT NULL DEFAULT 'mecanica'
    CHECK (transmision IN ('mecanica', 'automatica', 'electrica', 'hibrida'));
-- Tipo de auto: mecánico (de cambios), automático, eléctrico o híbrido
UPDATE vehiculos SET transmision = 'automatica' WHERE placa IN ('HKL-4821', 'HDE-7890', 'HAB-1234', 'HFG-6789');
UPDATE vehiculos SET transmision = 'hibrida' WHERE placa = 'HBC-9012';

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

PRAGMA user_version = 11;
