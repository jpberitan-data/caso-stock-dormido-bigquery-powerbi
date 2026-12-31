-- 04 · Los 15 productos donde más plata duerme
-- Técnicas: QUALIFY, participación acumulada

SELECT
  producto, rubro, stock, plata_en_stock, ultima_venta, dias_sin_vender, ultima_compra,
  ROUND(100 * SUM(plata_en_stock) OVER (ORDER BY plata_en_stock DESC, cod_producto) / SUM(plata_en_stock) OVER (), 1) AS pct_acumulado
FROM repuestos.cierre
WHERE situacion = 'Dormido'
QUALIFY ROW_NUMBER() OVER (ORDER BY plata_en_stock DESC, cod_producto) <= 15
ORDER BY plata_en_stock DESC, cod_producto;
