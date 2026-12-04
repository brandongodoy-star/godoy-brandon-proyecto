-- Recuperar la contraseña con un código que llega al correo de la cuenta.

-- Correo de cada cuenta (en las de mecánico, si falta, se usa el de su ficha)
ALTER TABLE usuarios ADD COLUMN correo TEXT;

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

PRAGMA user_version = 13;
