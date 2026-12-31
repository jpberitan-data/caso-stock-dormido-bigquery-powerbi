"""Arma el proyecto de Power BI (powerbi/CasoStockDormido.pbip): modelo conectado a BigQuery, medidas, cuatro páginas, tema y fondos.

Uso:  PROYECTO_BIGQUERY=mi-proyecto python3 scripts/armar_powerbi.py        (necesita Pillow)
"""
from tablero_pbi import *
import tablero_pbi as t_

t_.iniciar('CasoStockDormido', 'repuestos', 'Casa de repuestos inventada', [
    ('resumen', 'Resumen', '6 de cada 10 pesos del stock casi no se mueven'),
    ('dormida', 'La plata dormida', '$ 486 mil en productos sin una venta en seis meses'),
    ('falta', 'Lo que falta', 'Mientras tanto, faltó lo que sí se vende'),
    ('comprar', 'Qué comprar', 'Lo que duerme alcanzaba para el próximo pedido')])

# ---------------------------------------------------------------- modelo
bq('Productos', 'cierre', [('cod_producto', TXT), ('producto', TXT), ('rubro', TXT), ('proveedor', TXT), ('dias_de_entrega', INT), ('costo', NUM), ('precio', NUM), ('stock', INT), ('plata_en_stock', NUM), ('vendido_12m', INT), ('venta_12m', NUM), ('ganancia_12m', NUM), ('comprado_12m', INT),
   ('ultima_compra', DATE), ('ultima_venta', DATE), ('dias_sin_stock', INT), ('ganancia_perdida', NUM), ('situacion', TXT)], hidden=('cod_producto', 'dias_de_entrega', 'costo', 'precio', 'stock', 'plata_en_stock', 'vendido_12m', 'venta_12m', 'ganancia_12m', 'comprado_12m', 'ultima_compra', 'ultima_venta', 'dias_sin_stock', 'ganancia_perdida'))
bq('Diario', 'stock_diario', [('cod_producto', TXT), ('fecha', DATE), ('stock', INT)], hidden=('cod_producto', 'fecha', 'stock'))
bq('Mensual', 'stock_por_mes', [('mes', DATE), ('cod_producto', TXT), ('plata', NUM), ('grupo', TXT)], hidden=('mes', 'cod_producto', 'plata'))
bq('Pedido', 'pedido_sugerido', [('cod_producto', TXT), ('dias_de_entrega', INT), ('stock', INT), ('vende_por_mes', NUM), ('punto_de_pedido', INT), ('comprar', INT), ('plata', NUM)], hidden=('cod_producto', 'dias_de_entrega', 'stock', 'vende_por_mes', 'punto_de_pedido', 'comprar', 'plata'))
calendario('2025, 12, 1', '2026, 11, 30')
lista('Descuento', 'Descuento sobre el precio', [(f'{n}% menos', n) for n in (0, 20, 30, 40, 50, 60)])

DOR = 'Productos[situacion] = "Dormido"'
m('Plata en stock', 'Base', PESO, 'SUM ( Productos[plata_en_stock] )', 'Unidades al 30/11/2026 por lo que costó cada una.', ('C', 'sum(plata_en_stock)'))
m('Plata dormida', 'Base', PESO, f'CALCULATE ( [Plata en stock], KEEPFILTERS ( {DOR} ) )', 'Productos sin una sola venta en los últimos 180 días.', ('C', "sum(plata_en_stock) FILTER (WHERE situacion = 'Dormido')"))
m('Plata de más', 'Base', PESO, 'CALCULATE ( [Plata en stock], KEEPFILTERS ( Productos[situacion] = "De más" ) )', 'Se venden, pero lo que hay alcanza para 6 meses o más.', ('C', "sum(plata_en_stock) FILTER (WHERE situacion = 'De más')"))
m('Venta del año', 'Base', PESO, 'SUM ( Productos[venta_12m] )', '', ('C', 'sum(venta_12m)'))
m('Parte de la plata', 'Base', PCT0, 'DIVIDE ( [Plata en stock], CALCULATE ( [Plata en stock], REMOVEFILTERS ( Productos[situacion] ) ) )', '', ('C', 'sum(plata_en_stock) / sum(sum(plata_en_stock)) OVER ()'))
m('Parte de la venta', 'Base', PCT0, 'DIVIDE ( [Venta del año], CALCULATE ( [Venta del año], REMOVEFILTERS ( Productos[situacion] ) ) )', '', ('C', 'sum(venta_12m) / sum(sum(venta_12m)) OVER ()'))
m('Ganancia que se fue', 'Base', PESO, 'SUM ( Productos[ganancia_perdida] )', 'Días sin stock por lo que se vendía por día cuando había. Es una estimación.', ('C', 'sum(ganancia_perdida)'))
m('Cantidad de productos', 'Base', N0, 'COUNTROWS ( Productos )', '', ('C', 'count(*)'))
nd = lambda c: f"count(*) FILTER (WHERE situacion = '{c}')"
for c, n in (('Dormido', 'Texto dormida'), ('De más', 'Texto de más')):
    m(n, 'Formato', None, f'VAR N = COALESCE ( CALCULATE ( [Cantidad de productos], KEEPFILTERS ( Productos[situacion] = "{c}" ) ), 0 )\nRETURN\n    FORMAT ( COALESCE ( CALCULATE ( [Parte de la plata], Productos[situacion] = "{c}" ), 0 ), "0%" ) & " del stock, en " & N & IF ( N = 1, " producto", " productos" )', '',
      ('q', {(): f"SELECT round(100 * sum(plata_en_stock) FILTER (WHERE situacion = '{c}') / sum(plata_en_stock))::int || '% del stock, en ' || {nd(c)} || ' productos' FROM \"C\""}))
m('Texto stock', 'Formato', None, '"en " & COALESCE ( [Cantidad de productos], 0 ) & IF ( [Cantidad de productos] = 1, " producto", " productos" ) & ", al costo"', '', ('txt', 'Cantidad de productos', None, 'f', lambda x, y: f'en {x} productos, al costo'))
m('Texto se fue', 'Formato', None, '"por no tener qué vender, en 12 meses"', '', ('txt', 'Cantidad de productos', None, 'f', lambda x, y: 'por no tener qué vender, en 12 meses'))
m('Plata al cierre del mes', 'Base', PESO, 'SUM ( Mensual[plata] )', '', ('S', 'sum(plata)'))
m('Hay', 'Dormida', N0, 'SUM ( Productos[stock] )', 'Unidades al 30/11/2026.', ('C', 'sum(stock)'))
m('Última venta', 'Dormida', None, 'IF ( HASONEVALUE ( Productos[cod_producto] ), IF ( ISBLANK ( MAX ( Productos[ultima_venta] ) ), "Ninguna en el año", FORMAT ( MAX ( Productos[ultima_venta] ), "dd/mm/yyyy" ) ) )', '', ('C', "CASE WHEN count(*) = 1 THEN coalesce(strftime(max(ultima_venta), '%d/%m/%Y'), 'Ninguna en el año') END"))
m('Última compra', 'Dormida', None, 'IF ( HASONEVALUE ( Productos[cod_producto] ), IF ( ISBLANK ( MAX ( Productos[ultima_compra] ) ), "Antes de dic 25", FORMAT ( MAX ( Productos[ultima_compra] ), "dd/mm/yyyy" ) ) )', '', ('C', "CASE WHEN count(*) = 1 THEN coalesce(strftime(max(ultima_compra), '%d/%m/%Y'), 'Antes de dic 25') END"))
m('Entra si se liquida', 'Dormida', PESO, f'( 1 - SELECTEDVALUE ( Descuento[Valor], 40 ) / 100 ) * CALCULATE ( SUMX ( Productos, Productos[stock] * Productos[precio] ), KEEPFILTERS ( {DOR} ) )', 'Si se vende todo lo dormido con ese descuento sobre el precio de lista.', ('C', "0.6 * sum(stock * precio) FILTER (WHERE situacion = 'Dormido')"))
m('Texto liquida', 'Formato', None, '"costó " & FORMAT ( COALESCE ( [Plata dormida], 0 ), "$ #,0;-$ #,0;$ 0" )', '', ('txt', 'Plata dormida', None, 'costó', ''))
m('Ganancia perdida, los 10 primeros', 'Faltantes', PESO, 'IF ( RANKX ( ALLSELECTED ( Productos[cod_producto], Productos[producto] ), [Ganancia que se fue] ) <= 10, [Ganancia que se fue] )', '', ('q', {('producto',): 'SELECT producto, sum(ganancia_perdida) g FROM "C" GROUP BY 1 ORDER BY 2 DESC LIMIT 10'}))
m('Días sin stock', 'Faltantes', N0, 'SUM ( Productos[dias_sin_stock] )', 'Días abiertos en que no había para vender.', ('C', 'sum(dias_sin_stock)'))
m('Tarda en llegar', 'Pedido', N0, 'IF ( HASONEVALUE ( Productos[cod_producto] ), MAX ( Pedido[dias_de_entrega] ) )', 'Días que demora el proveedor. Solo para los productos del pedido.', ('G', 'max(dias_de_entrega)'))
m('Unidades en la estantería', 'Faltantes', N0, 'SUM ( Diario[stock] )', 'Al cierre de cada día.', ('D', 'sum(stock)'))
m('Productos que faltaron', 'Faltantes', N0, 'CALCULATE ( [Cantidad de productos], KEEPFILTERS ( Productos[dias_sin_stock] > 0 ) )', '', ('C', 'count(*) FILTER (WHERE dias_sin_stock > 0)'))
m('Sin stock hoy', 'Faltantes', N0, 'CALCULATE ( [Cantidad de productos], KEEPFILTERS ( Productos[situacion] = "Sin stock" ) )', 'Al 30/11/2026.', ('C', nd('Sin stock')))
m('Productos para pedir', 'Pedido', N0, 'COUNTROWS ( Pedido )', '', ('G', 'count(*)'))
m('Cuesta el pedido', 'Pedido', PESO, 'SUM ( Pedido[plata] )', '', ('G', 'sum(plata)'))
m('Quedan', 'Pedido', N0, 'SUM ( Pedido[stock] )', '', ('G', 'sum(stock)'))
m('Se venden por mes', 'Pedido', N0, 'SUM ( Pedido[vende_por_mes] )', '', ('G', 'sum(vende_por_mes)'))
m('Comprar', 'Pedido', N0, 'SUM ( Pedido[comprar] )', '', ('G', 'sum(comprar)'))
cero('Plata en stock', 'Ganancia que se fue', 'Plata dormida', 'Plata de más', 'Entra si se liquida', 'Productos para pedir', 'Cuesta el pedido')
cerrar_modelo([('Diario', 'fecha', 'Calendario', 'Date'), ('Diario', 'cod_producto', 'Productos', 'cod_producto'), ('Mensual', 'mes', 'Calendario', 'Date'), ('Mensual', 'cod_producto', 'Productos', 'cod_producto'), ('Pedido', 'cod_producto', 'Productos', 'cod_producto')])

# ---------------------------------------------------------------- páginas
encabezados({'resumen': 'Al 30/11/2026. Dormido: ni una venta en 180 días. De más: se vende, pero lo que hay alcanza para 6 meses o más',
             'dormida': 'Productos con stock al 30/11/2026 y sin una venta en los últimos 180 días',
             'falta': 'Días abiertos sin stock entre diciembre de 2025 y noviembre de 2026. La ganancia que se fue es una estimación',
             'comprar': 'Pedido sugerido al 30/11/2026: solo lo que se vende y no llega hasta la próxima entrega'})
RUB, PRO = ('Productos', 'rubro', 'Rubro'), ('Productos', 'proveedor', 'Proveedor')
mes = (FC('Calendario', 'Mes'), 'Ascending'); GRU = {'Hoy se vende': VERDE, 'Hoy casi no se mueve': ORO}
PRODUCTO = (FC('Productos', 'producto'), 'Producto')

p = 'resumen'; filtros(p, [RUB, PRO], an=220)
for i, (t, md, b) in enumerate([('Plata en la estantería', 'Plata en stock (o cero)', 'Texto stock'), ('Dormida', 'Plata dormida (o cero)', 'Texto dormida'), ('De más', 'Plata de más (o cero)', 'Texto de más'), ('Ganancia que se fue', 'Ganancia que se fue (o cero)', 'Texto se fue')]):
    tarjeta(p, f'k{i}', X + i * (MEDIO + 12), 160, MEDIO, t, md, b)
vis(p, 'partes', 'clusteredBarChart', X, 272, 520, 432, roles={"Category": [(FC('Productos', 'situacion'), 'Situación')], "Y": [FM('Parte de la plata'), FM('Parte de la venta')]}, title='Dónde está la plata y de dónde sale la venta', sort=(FM('Parte de la plata'), 'Descending'),
    obj=dict(BARRAS, dataPoint=[color('Parte de la plata', ORO), color('Parte de la venta', VERDE)]))
vis(p, 'meses', 'columnChart', X + 532, 272, 520, 224, roles={"Category": [FC('Calendario', 'Mes')], "Series": [(FC('Mensual', 'grupo'), 'Cómo está hoy')], "Y": [FM('Plata al cierre del mes')]}, title='Plata en la estantería cada mes, según cómo está hoy cada producto', sort=mes,
    obj={"dataPoint": [color_de('Mensual', 'grupo', c, k) for c, k in GRU.items()], "categoryAxis": P(showAxisTitle=NO)}, prev=dict(serie=GRU))
panel(p, X + 532, 508, 520, 196, 'Qué dicen los números', ['En la estantería hay $ 1,25 millones. $ 757 mil están en productos que no se venden o que alcanzan para medio año, y esos productos trajeron 2 de cada 100 pesos de la venta.', 'Al mismo tiempo se fueron $ 241 mil de ganancia por quedarse sin lo que la gente pide. (Total, sin filtros.)'])
solo_filtros(p)   # cada tarjeta ya mira una situación

p = 'dormida'; filtros(p, [RUB, PRO], an=220)
DORM = ('Productos', 'situacion', ['Dormido'])
vis(p, 'tabla', 'tableEx', X, 160, 640, 544, roles={"Values": [PRODUCTO, FM('Hay'), (FM('Plata en stock'), 'Plata'), FM('Última venta'), FM('Última compra')]}, title='Los productos donde más plata duerme', sort=(FM('Plata en stock'), 'Descending'), solo=DORM, obj={"grid": P(rowPadding=L('2D')), "total": P(totals=NO)})
vis(p, 'rubros', 'clusteredBarChart', X + 652, 160, 400, 322, roles={"Category": [(FC('Productos', 'rubro'), 'Rubro')], "Y": [FM('Plata dormida')]}, title='Por rubro', sort=(FM('Plata dormida'), 'Descending'), obj=dict(BARRAS, categoryAxis=P(showAxisTitle=NO, maxMarginFactor=L('50L'), preferredCategoryWidth=L('20D'), innerPadding=L('20D'), fontSize=L('9D')), dataPoint=P(fill=C(ORO))))
t_.OSC.setdefault(p, []).append((X + 652, 492, 400, 212))
texto(p, 'perilla', X + 664, 493, 380, 50, [[('¿Y si lo liquidás?', '12pt', ORO, True)], [('Vendido todo, con el descuento que elijas.', '11pt', '#FFFAF4', False)]], cont={"padding": P(top=L('0D'), bottom=L('0D'))})
filtro(p, X + 672, 543, 360, 'Descuento', 'Descuento sobre el precio', 'Descuento sobre el precio', '40% menos')
tarjeta(p, 'entra', X + 672, 609, 360, 'Entra a la caja', 'Entra si se liquida (o cero)', 'Texto liquida', al=89)

p = 'falta'
for i, (t, md) in enumerate([('Ganancia que se fue', 'Ganancia que se fue'), ('Productos que faltaron alguna vez', 'Productos que faltaron'), ('Sin stock al 30/11', 'Sin stock hoy')]):
    tarjeta(p, f'k{i}', X + i * 355, 92, 342, t, md, al=84)
vis(p, 'diez', 'clusteredBarChart', X, 188, 420, 516, roles={"Category": [PRODUCTO], "Y": [(FM('Ganancia perdida, los 10 primeros'), 'Ganancia que se fue')], "Tooltips": [FM('Días sin stock')]}, title='Los 10 faltantes que más costaron', sort=(FM('Ganancia perdida, los 10 primeros'), 'Descending'), obj=dict(BARRAS, dataPoint=P(fill=C(ROJO))))
filtro(p, X + 432, 188, 300, 'Productos', 'producto', 'Producto para la curva (los que faltaron)', 'Pastillas mod. G', mayor=('Productos', 'dias_sin_stock'))
vis(p, 'curva', 'lineChart', X + 432, 262, 620, 246, roles={"Category": [FC('Calendario', 'Date')], "Y": [FM('Unidades en la estantería')]}, title='Cuántas había cada día. Donde toca el cero, no había para vender', sort=(FC('Calendario', 'Date'), 'Ascending'),
    obj={"dataPoint": [color('Unidades en la estantería', VERDE)], "lineStyles": P(strokeWidth=L('2D')), "legend": P(show=NO), "categoryAxis": P(showAxisTitle=NO, axisType=T('Scalar')), "valueAxis": P(start=L('0D'))})
panel(p, X + 432, 520, 620, 184, 'Por qué pasa', ['Se pide cuando ya queda muy poco. Con el importador, que tarda 35 días en entregar, eso sale caro: el Carburador mod. B faltó 55 días abiertos y el Kit de cilindro mod. E, 106.', 'La plata para pedir antes sale de dejar de comprar lo que no se vende.'])
no_filtra(p, 'fproducto', 'k0', 'k1', 'k2', 'diez')
solo_filtros(p)   # el producto de la curva lo elige el filtro: si también lo eligiera la barra, quedaría vacía

p = 'comprar'; filtros(p, [PRO, RUB], an=220)
for i, (t, md) in enumerate([('Productos para pedir', 'Productos para pedir (o cero)'), ('Cuesta el pedido', 'Cuesta el pedido (o cero)'), ('Plata dormida', 'Plata dormida (o cero)')]):
    tarjeta(p, f'k{i}', X + i * 217, 160, 206, t, md, al=84)
vis(p, 'tabla', 'tableEx', X, 256, 640, 448, roles={"Values": [PRODUCTO, FM('Quedan'), FM('Se venden por mes'), FM('Tarda en llegar'), FM('Comprar'), (FM('Cuesta el pedido'), 'Cuesta')]}, title='El pedido, de mayor a menor plata', sort=(FM('Cuesta el pedido'), 'Descending'), obj={"grid": P(rowPadding=L('2D')), "total": P(totals=NO)})
vis(p, 'prov', 'clusteredBarChart', X + 652, 160, 400, 180, roles={"Category": [(FC('Productos', 'proveedor'), 'Proveedor')], "Y": [FM('Cuesta el pedido')]}, title='A quién pedirle', sort=(FM('Cuesta el pedido'), 'Descending'), obj=dict(BARRAS, dataPoint=P(fill=C(ORO))))
panel(p, X + 652, 352, 400, 352, 'La regla del pedido', ['Se pide cuando lo que queda no alcanza para los días que tarda el proveedor más una semana. Se compra para un mes más.', 'Lo que no se vendió en seis meses, o vende menos de uno por mes, no entra, aunque el precio por cantidad sea bueno. En el año se fueron $ 283 mil en productos que ya sobraban.', 'El pedido sale $ 445 mil. En la estantería duermen $ 486 mil.', '(Total, sin filtros.)'])
cerrar_informe()
