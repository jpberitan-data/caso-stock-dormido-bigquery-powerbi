-- 07 · El pedido de diciembre: qué comprar y cuánto
-- Punto de pedido: lo que se vende mientras el proveedor entrega, más una semana de respaldo.
-- Se compra para llegar a ese punto más un mes de venta.
-- Técnicas: CEIL, GREATEST, reglas de negocio escritas en la consulta

CREATE OR REPLACE TABLE repuestos.pedido_sugerido AS
SELECT
  cod_producto, producto, rubro, proveedor, dias_de_entrega, stock,
  ROUND(ritmo_diario * 26, 1) AS vende_por_mes,
  CAST(CEIL(ritmo_diario * (dias_de_entrega * 6 / 7 + 6)) AS INT64) AS punto_de_pedido,
  CAST(GREATEST(0, CEIL(ritmo_diario * (dias_de_entrega * 6 / 7 + 6 + 26)) - stock) AS INT64) AS comprar,
  costo * CAST(GREATEST(0, CEIL(ritmo_diario * (dias_de_entrega * 6 / 7 + 6 + 26)) - stock) AS INT64) AS plata
FROM repuestos.cierre
WHERE vendido_180d > 0
  AND ritmo_diario * 26 >= 1                                                  -- vende al menos uno por mes
  AND stock <= CEIL(ritmo_diario * (dias_de_entrega * 6 / 7 + 6));

SELECT proveedor, COUNT(*) AS productos, SUM(comprar) AS unidades, SUM(plata) AS plata
FROM repuestos.pedido_sugerido
GROUP BY proveedor
ORDER BY plata DESC;
