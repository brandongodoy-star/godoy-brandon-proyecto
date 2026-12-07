-- Clases de auto: se agrega el semiautomático (CVT o doble embrague). La gama (baja, media o
-- de lujo) ya no se elige a mano: database.py la vuelve a calcular con los datos de cada auto.

CREATE TABLE vehiculos_nueva (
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
INSERT INTO vehiculos_nueva (id, placa, marca, modelo, anio, cliente_id, categoria, transmision)
SELECT id, placa, marca, modelo, anio, cliente_id, categoria, transmision FROM vehiculos;
DROP TABLE vehiculos;
ALTER TABLE vehiculos_nueva RENAME TO vehiculos;

PRAGMA user_version = 17;
