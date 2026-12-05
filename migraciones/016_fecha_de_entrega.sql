-- Fecha en que se entregó cada proyecto: el tablero muestra los entregados de la semana
-- y los de semanas anteriores pasan al historial de proyectos.

ALTER TABLE ordenes_servicio ADD COLUMN fecha_entrega TEXT;

CREATE TRIGGER orden_entregada AFTER UPDATE OF estado ON ordenes_servicio
WHEN NEW.estado = 'entregado' AND OLD.estado <> 'entregado'
BEGIN
    UPDATE ordenes_servicio SET fecha_entrega = date('now', 'localtime') WHERE id = NEW.id;
END;

-- Los que ya estaban entregados: el día en que quedaron listos (o el de ingreso)
UPDATE ordenes_servicio SET fecha_entrega = COALESCE(fecha_listo, fecha_ingreso)
WHERE estado = 'entregado';

PRAGMA user_version = 16;
