-- 02 · Controlar antes de mirar resultados
-- Pregunta: ¿el stock que da la cuenta es el que hay en la estantería?
-- Técnicas: ASSERT, y conciliación contra un conteo físico

ASSERT (SELECT COUNT(*) FROM repuestos.crudo_movimientos)
     = (SELECT COUNT(*) FROM repuestos.movimientos)
     + (SELECT COUNTIF(motivo_descarte IS NOT NULL) FROM repuestos.movimientos_revisados)
  AS 'Hay movimientos que no están ni en la tabla limpia ni en los descartados';

ASSERT NOT EXISTS (
  SELECT 1 FROM repuestos.movimientos WHERE fecha IS NULL OR cantidad IS NULL OR tipo NOT IN ('Venta', 'Compra', 'Stock inicial', 'Ajuste'))
  AS 'Quedó un valor sin poder leer';

ASSERT NOT EXISTS (SELECT 1 FROM repuestos.stock_diario WHERE stock < 0)
  AS 'El stock de un producto da negativo: falta una compra o sobra una venta';

ASSERT (SELECT SUM(efecto) FROM repuestos.movimientos)
     = (SELECT SUM(stock) FROM repuestos.stock_diario WHERE fecha = DATE '2026-11-30')
  AS 'El stock del último día no es la suma de los movimientos';

-- Contra el conteo físico: qué parte coincide y cuánta plata falta
SELECT
  COUNT(*) AS productos,
  COUNTIF(c.contado = s.stock) AS coinciden,
  SUM(s.stock - c.contado) AS unidades_que_faltan,
  SUM((s.stock - c.contado) * p.costo) AS plata_que_falta
FROM repuestos.stock_diario AS s
JOIN (SELECT cod_producto, CAST(contado AS INT64) AS contado FROM repuestos.crudo_conteo) AS c USING (cod_producto)
JOIN repuestos.productos AS p USING (cod_producto)
WHERE s.fecha = DATE '2026-11-30';
