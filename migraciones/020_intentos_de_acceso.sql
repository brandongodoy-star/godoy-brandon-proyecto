-- Inicios de sesión fallidos: con muchos seguidos la cuenta (o la dirección) se bloquea unos minutos
CREATE TABLE intentos_acceso (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    ip       TEXT NOT NULL,
    fecha    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX idx_intentos_usuario ON intentos_acceso(username, fecha);
CREATE INDEX idx_intentos_ip ON intentos_acceso(ip, fecha);

PRAGMA user_version = 20;
