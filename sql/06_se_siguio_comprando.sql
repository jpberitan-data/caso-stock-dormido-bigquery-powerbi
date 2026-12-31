-- 06 · ¿Se siguió comprando lo que no se vende?
-- Para cada compra: para cuántos meses alcanzaba lo que ya había ese día, al ritmo de venta del año.
-- Técnicas: JOIN con el stock del día anterior, tramos con CASE

WITH compras AS (
  SELECT m.cod_producto, m.fecha, m.cantidad, m.cantidad * c.costo AS plata, c.ritmo_diario,
         s.stock - m.cantidad + s.vendido AS habia
  FROM repuestos.movimientos AS m
  JOIN repuestos.cierre AS c USING (cod_producto)
  JOIN repuestos.stock_diario AS s ON s.cod_producto = m.cod_producto AND s.fecha = m.fecha
  WHERE m.tipo = 'Compra'
)
SELECT
  CASE
    WHEN COALESCE(ritmo_diario, 0) = 0 THEN '4. No se vendió ni uno en el año'
    WHEN habia / (ritmo_diario * 26) >= 6 THEN '3. Ya había para 6 meses o más'
    WHEN habia / (ritmo_diario * 26) >= 1 THEN '2. Ya había para 1 a 6 meses'
    ELSE '1. Hacía falta: quedaba para menos de un mes'
  END AS cuando_se_compro,
  COUNT(*) AS compras, SUM(cantidad) AS unidades, SUM(plata) AS plata,
  ROUND(100 * SUM(plata) / SUM(SUM(plata)) OVER (), 1) AS pct_plata
FROM compras
GROUP BY cuando_se_compro
ORDER BY cuando_se_compro;
