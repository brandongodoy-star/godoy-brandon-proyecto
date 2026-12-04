-- Datos del proveedor en cada producto del almacén: su tanda (lote) actual y su costo unitario.
-- Al hacer un pedido se ponen solos (junto con el código) y ya no se cambian en el pedido.

ALTER TABLE repuestos ADD COLUMN costo REAL CHECK (costo IS NULL OR costo > 0);
ALTER TABLE repuestos ADD COLUMN tanda TEXT;

-- Lo último que facturó el proveedor; si nunca se le ha comprado, un costo de referencia y un lote del taller
UPDATE repuestos SET
    costo = COALESCE(
        (SELECT d.costo_unitario FROM detalle_pedido d JOIN pedidos p ON p.id = d.pedido_id
         WHERE d.repuesto_id = repuestos.id AND d.costo_unitario IS NOT NULL AND p.factura_en IS NOT NULL
         ORDER BY d.id DESC LIMIT 1),
        ROUND(precio * 0.6, 2)),
    tanda = COALESCE(
        (SELECT d.tanda FROM detalle_pedido d JOIN pedidos p ON p.id = d.pedido_id
         WHERE d.repuesto_id = repuestos.id AND d.tanda IS NOT NULL AND p.factura_en IS NOT NULL
         ORDER BY d.id DESC LIMIT 1),
        printf('T-%04d', 4300 + id));

-- Los pedidos que esperaban la factura toman los datos del almacén
UPDATE detalle_pedido SET
    tanda = COALESCE(tanda, (SELECT r.tanda FROM repuestos r WHERE r.id = detalle_pedido.repuesto_id)),
    costo_unitario = COALESCE(costo_unitario, (SELECT r.costo FROM repuestos r WHERE r.id = detalle_pedido.repuesto_id))
WHERE repuesto_id IS NOT NULL
  AND pedido_id IN (SELECT id FROM pedidos WHERE factura_en IS NULL);
UPDATE pedidos SET factura_en = fecha
WHERE factura_en IS NULL AND NOT EXISTS (
    SELECT 1 FROM detalle_pedido d WHERE d.pedido_id = pedidos.id AND (d.tanda IS NULL OR d.costo_unitario IS NULL));
-- El PDF guardado se vuelve a armar con los datos completos
UPDATE pedidos SET pdf = NULL;

PRAGMA user_version = 15;
