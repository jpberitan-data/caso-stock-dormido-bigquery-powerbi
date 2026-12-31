-- 05 · Sobra plata en la estantería. ¿Y qué falta?
-- Los días sin stock de lo que sí se vende, y la ganancia que se fue con ellos.
-- La ganancia perdida es una estimación: días sin stock por lo que se vendía por día cuando había.
-- Técnicas: RANK por ventas, estimación por ritmo

SELECT
  RANK() OVER (ORDER BY vendido_12m DESC) AS puesto_en_ventas,
  producto, proveedor, dias_de_entrega, vendido_12m, dias_sin_stock, unidades_perdidas, ganancia_perdida
FROM repuestos.cierre
QUALIFY ROW_NUMBER() OVER (ORDER BY ganancia_perdida DESC) <= 15
ORDER BY ganancia_perdida DESC;
