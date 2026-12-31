-- 03 · La foto del cierre: ¿en qué está la plata?
-- Una fila por producto al 30/11/2026, con hace cuánto no se vende y para cuántos meses alcanza.
-- «Dormido» es lo que no tuvo ni una venta en los últimos 180 días. «De más», lo que alcanza para 6 meses o más.
-- Técnicas: agregación por ventana de fechas, CASE para clasificar, tabla que usa el tablero

CREATE OR REPLACE TABLE repuestos.cierre AS
WITH ventas AS (
  SELECT
    cod_producto,
    SUM(vendido) AS vendido_12m,
    SUM(IF(fecha > DATE_SUB(DATE '2026-11-30', INTERVAL 180 DAY), vendido, 0)) AS vendido_180d,
    MAX(IF(vendido > 0, fecha, NULL)) AS ultima_venta,
    COUNTIF(stock > 0 OR vendido > 0) AS dias_con_stock,
    COUNTIF(stock = 0 AND vendido = 0) AS dias_sin_stock,
    MAX(IF(fecha = DATE '2026-11-30', stock, NULL)) AS stock
  FROM repuestos.stock_diario
  GROUP BY cod_producto
),
compras AS (
  SELECT cod_producto, SUM(cantidad) AS comprado_12m, MAX(fecha) AS ultima_compra
  FROM repuestos.movimientos WHERE tipo = 'Compra' GROUP BY cod_producto
),
cuenta AS (
  SELECT
    p.cod_producto, p.producto, p.rubro, p.proveedor, p.dias_de_entrega, p.costo, p.precio,
    v.stock, v.stock * p.costo AS plata_en_stock,
    v.vendido_12m, v.vendido_180d, v.vendido_12m * p.precio AS venta_12m, v.vendido_12m * (p.precio - p.costo) AS ganancia_12m,
    COALESCE(c.comprado_12m, 0) AS comprado_12m, c.ultima_compra, v.ultima_venta,
    DATE_DIFF(DATE '2026-11-30', v.ultima_venta, DAY) AS dias_sin_vender,
    v.dias_con_stock, v.dias_sin_stock,
    -- ritmo: lo que se vende por día cuando hay
    SAFE_DIVIDE(v.vendido_12m, v.dias_con_stock) AS ritmo_diario
  FROM repuestos.productos AS p
  JOIN ventas AS v USING (cod_producto)
  LEFT JOIN compras AS c USING (cod_producto)
)
SELECT
  *,
  ROUND(SAFE_DIVIDE(stock, ritmo_diario * 26), 1) AS meses_que_alcanza,       -- 26 días abiertos por mes
  ROUND(dias_sin_stock * ritmo_diario, 1) AS unidades_perdidas,
  ROUND(dias_sin_stock * ritmo_diario * (precio - costo), 0) AS ganancia_perdida,
  CASE
    WHEN stock = 0 THEN 'Sin stock'
    WHEN vendido_180d = 0 THEN 'Dormido'
    WHEN stock >= ritmo_diario * 26 * 6 THEN 'De más'
    ELSE 'Se mueve'
  END AS situacion
FROM cuenta;

-- Cuánta plata había en la estantería al cierre de cada mes, producto por producto.
-- El grupo es el de hoy: así se ve desde cuándo está ahí la plata de lo que hoy casi no se mueve.
CREATE OR REPLACE TABLE repuestos.stock_por_mes AS
WITH ultimo_dia AS (
  SELECT LAST_DAY(fecha, MONTH) AS mes, MAX(fecha) AS fecha FROM repuestos.stock_diario GROUP BY mes
)
SELECT
  u.mes, s.cod_producto, s.stock * c.costo AS plata,
  IF(c.situacion IN ('Dormido', 'De más'), 'Hoy casi no se mueve', 'Hoy se vende') AS grupo
FROM ultimo_dia AS u
JOIN repuestos.stock_diario AS s USING (fecha)
JOIN repuestos.cierre AS c USING (cod_producto);

SELECT
  situacion, COUNT(*) AS productos, SUM(stock) AS unidades, SUM(plata_en_stock) AS plata,
  ROUND(100 * SUM(plata_en_stock) / SUM(SUM(plata_en_stock)) OVER (), 1) AS pct_plata,
  SUM(venta_12m) AS venta_12m,
  ROUND(100 * SUM(venta_12m) / SUM(SUM(venta_12m)) OVER (), 1) AS pct_venta
FROM repuestos.cierre
GROUP BY situacion
ORDER BY plata DESC;
