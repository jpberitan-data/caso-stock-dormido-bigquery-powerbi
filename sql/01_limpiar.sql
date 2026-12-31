-- 01 · Limpiar y armar la base
-- Pregunta: ¿cuánto había de cada producto, cada día?
-- Técnicas: SAFE.PARSE_DATE, ROW_NUMBER() para las repetidas, GENERATE_DATE_ARRAY, suma acumulada con ventana para reconstruir el stock
-- Las tablas crudas entran con todas las columnas como STRING: así ningún valor raro se pierde al cargar.

CREATE OR REPLACE TABLE repuestos.productos AS
SELECT
  cod_producto, producto, rubro, proveedor,
  CAST(dias_de_entrega AS INT64) AS dias_de_entrega,
  CAST(costo AS NUMERIC) AS costo, CAST(precio AS NUMERIC) AS precio
FROM repuestos.crudo_productos;

-- Mismas filas que el archivo, con cada valor en su tipo y el motivo de descarte
CREATE OR REPLACE TABLE repuestos.movimientos_revisados AS
WITH tipados AS (
  SELECT
    SAFE_CAST(id_movimiento AS INT64) AS id_movimiento,
    COALESCE(SAFE.PARSE_DATE('%Y-%m-%d', fecha), SAFE.PARSE_DATE('%d/%m/%Y', fecha)) AS fecha,
    UPPER(TRIM(cod_producto)) AS cod_producto,
    CONCAT(UPPER(SUBSTR(TRIM(tipo), 1, 1)), LOWER(SUBSTR(TRIM(tipo), 2))) AS tipo,
    SAFE_CAST(cantidad AS INT64) AS cantidad
  FROM repuestos.crudo_movimientos
)
SELECT
  *,
  CASE
    WHEN cod_producto = 'PRUEBA' THEN 'Prueba del sistema'
    WHEN ROW_NUMBER() OVER (PARTITION BY id_movimiento ORDER BY fecha) > 1 THEN 'Movimiento repetido'
  END AS motivo_descarte
FROM tipados;

-- Las ventas restan, las compras y el stock inicial suman
CREATE OR REPLACE TABLE repuestos.movimientos
CLUSTER BY cod_producto, fecha AS
SELECT id_movimiento, fecha, cod_producto, tipo, cantidad,
       IF(tipo = 'Venta', -cantidad, cantidad) AS efecto
FROM repuestos.movimientos_revisados
WHERE motivo_descarte IS NULL;

-- El stock de cada producto al cierre de cada día abierto (los domingos está cerrado)
CREATE OR REPLACE TABLE repuestos.stock_diario
CLUSTER BY cod_producto, fecha AS
WITH grilla AS (
  SELECT p.cod_producto, f AS fecha
  FROM repuestos.productos AS p
  CROSS JOIN UNNEST(GENERATE_DATE_ARRAY(DATE '2025-12-01', DATE '2026-11-30')) AS f
  WHERE EXTRACT(DAYOFWEEK FROM f) != 1
),
por_dia AS (
  SELECT cod_producto, fecha, SUM(efecto) AS efecto, SUM(IF(tipo = 'Venta', cantidad, 0)) AS vendido
  FROM repuestos.movimientos
  GROUP BY cod_producto, fecha
)
SELECT
  g.cod_producto, g.fecha,
  COALESCE(d.vendido, 0) AS vendido,
  SUM(COALESCE(d.efecto, 0)) OVER (PARTITION BY g.cod_producto ORDER BY g.fecha) AS stock
FROM grilla AS g
LEFT JOIN por_dia AS d ON d.cod_producto = g.cod_producto AND d.fecha = g.fecha;
