-- Compras a proveedor: cada producto del almacén tiene su código, la tanda y el costo los pone el proveedor
-- en su factura (y ya no se cambian), y el pedido se paga con un comprobante para firmar.

-- Código de cada producto del almacén: el último que usó el proveedor o uno del taller (REP-0001…)
ALTER TABLE repuestos ADD COLUMN codigo TEXT;
UPDATE repuestos SET codigo = COALESCE(
    (SELECT d.codigo FROM detalle_pedido d WHERE d.repuesto_id = repuestos.id AND d.codigo <> '' ORDER BY d.id DESC LIMIT 1),
    printf('REP-%04d', id));
-- Si dos productos quedaron con el mismo código, cada uno se queda con el suyo del taller
UPDATE repuestos SET codigo = printf('REP-%04d', id)
WHERE codigo IN (SELECT codigo FROM repuestos GROUP BY codigo HAVING COUNT(*) > 1);
CREATE UNIQUE INDEX idx_repuestos_codigo ON repuestos(codigo);
-- Los productos nuevos del almacén reciben su código solos
CREATE TRIGGER codigo_repuesto AFTER INSERT ON repuestos WHEN NEW.codigo IS NULL
BEGIN
    UPDATE repuestos SET codigo = printf('REP-%04d', NEW.id) WHERE id = NEW.id;
END;

-- Factura del proveedor (cuándo se registró: desde ahí la tanda y el costo no cambian) y el pago del pedido
ALTER TABLE pedidos ADD COLUMN factura_en TEXT;
ALTER TABLE pedidos ADD COLUMN pagado_por TEXT;
ALTER TABLE pedidos ADD COLUMN fecha_pago TEXT;
ALTER TABLE pedidos ADD COLUMN metodo_pago TEXT CHECK (metodo_pago IS NULL OR metodo_pago IN ('efectivo', 'tarjeta', 'transferencia'));
ALTER TABLE pedidos ADD COLUMN comprobante_pago BLOB;

-- Los pedidos que ya salieron con tanda y costo en todos sus productos ya tienen su factura
UPDATE pedidos SET factura_en = COALESCE(fecha_envio, fecha)
WHERE estado <> 'pedido' AND NOT EXISTS (
    SELECT 1 FROM detalle_pedido d WHERE d.pedido_id = pedidos.id AND (d.tanda IS NULL OR d.costo_unitario IS NULL));
-- El PDF guardado se vuelve a armar con los totales y el pago
UPDATE pedidos SET pdf = NULL;

PRAGMA user_version = 14;
