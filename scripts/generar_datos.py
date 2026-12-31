"""Genera los archivos crudos de una casa de repuestos de moto INVENTADA, con errores puestos a propósito.

Uso:  python3 scripts/generar_datos.py
No usa datos de ningún negocio real: los productos son genéricos, sin marcas, y los precios son inventados.
Con la misma semilla sale siempre lo mismo.
"""
import csv, math, os, random
from datetime import date, timedelta

R = random.Random(99)
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
INI, FIN = date(2025, 12, 1), date(2026, 11, 30)


def guardar(nombre, cab, filas):
    with open(f'{B}/datos/crudo/{nombre}.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(cab); w.writerows(filas)


MED = {'Cubiertas': ['2.50-17', '2.75-17', '2.75-18', '3.00-18', '80/100-14', '90/90-14', '90/90-18', '100/90-17', '100/90-18', '110/80-17', '110/90-17', '120/70-17', '120/80-17', '120/90-17', '130/70-17', '140/70-17'],
       'Cámaras': ['aro 14', 'aro 16', 'aro 17', 'aro 18', 'aro 19', 'aro 21'], 'Cadenas': ['420 x 106', '420 x 118', '428 x 112', '428 x 118', '428 x 128', '520 x 112', '520 x 120'],
       'Transmisión': [f'Piñón {n} dientes' for n in range(13, 18)] + [f'Corona {n} dientes' for n in (36, 38, 40, 41, 42, 43, 45, 47, 50)],
       'Baterías': ['4 Ah', '5 Ah', '6,5 Ah', '7 Ah', '9 Ah', '12 Ah'], 'Bujías': ['corta', 'corta resistiva', 'larga', 'larga resistiva', 'iridio corta', 'iridio larga'],
       'Frenos': [f'Pastillas mod. {c}' for c in 'ABCDEFGHJK'] + [f'Zapatas mod. {c}' for c in 'ABCDEF'] + ['Líquido de freno 250 cc', 'Disco delantero mod. A', 'Disco delantero mod. B', 'Disco trasero mod. A'],
       'Filtros': [f'de aire mod. {c}' for c in 'ABCDEFGH'] + [f'de aceite mod. {c}' for c in 'ABCDE'] + ['de nafta'],
       'Lubricantes': ['Aceite 4T 1 L', 'Aceite 4T sintético 1 L', 'Aceite 2T 500 cc', 'Aceite de caja 1 L', 'Grasa para cadena', 'Limpiador de carburador'],
       'Luces': ['Lámpara de faro común', 'Lámpara de faro LED', 'Lámpara de stop', 'Lámpara de giro', 'Giro delantero', 'Giro trasero', 'Faro trasero mod. A', 'Faro trasero mod. B', 'Relé de giros'],
       'Espejos y manillar': [f'Espejo izquierdo mod. {c}' for c in 'ABCDE'] + [f'Espejo derecho mod. {c}' for c in 'ABCDE'] + [f'Manija de freno mod. {c}' for c in 'ABC'] + [f'Manija de embrague mod. {c}' for c in 'ABC'] + ['Puños de goma', 'Puños deportivos'],
       'Cables': [f'{x} mod. {c}' for x in ('Cable de embrague', 'Cable de acelerador', 'Cable de freno') for c in 'ABCD'], 'Motor': [f'Juego de juntas mod. {c}' for c in 'ABCDEF'] + [f'Kit de cilindro mod. {c}' for c in 'ABCDE'] + [f'Carburador mod. {c}' for c in 'ABCD'] + ['Retenes de horquilla', 'Rulemán de rueda', 'Disco de embrague mod. A', 'Disco de embrague mod. B'],
       'Accesorios': ['Funda para moto', 'Baúl 30 L', 'Baúl 45 L', 'Parrilla trasera mod. A', 'Parrilla trasera mod. B', 'Candado de disco', 'Traba de manubrio', 'Soporte de celular', 'Guantes de verano', 'Guantes de invierno', 'Casco talle S', 'Casco talle M', 'Casco talle L', 'Casco talle XL', 'Impermeable talle M', 'Impermeable talle L', 'Impermeable talle XL']}
COS = {'Cubiertas': (950, 2400), 'Cámaras': (170, 290), 'Cadenas': (420, 1100), 'Transmisión': (160, 620), 'Baterías': (750, 1900), 'Bujías': (75, 380), 'Frenos': (140, 900), 'Filtros': (110, 340), 'Lubricantes': (150, 520),
       'Luces': (45, 780), 'Espejos y manillar': (120, 420), 'Cables': (95, 230), 'Motor': (210, 3600), 'Accesorios': (260, 2700)}
DEM = {'Cubiertas': 1.0, 'Cámaras': 1.8, 'Cadenas': .8, 'Transmisión': .6, 'Baterías': 1.0, 'Bujías': 2.4, 'Frenos': 1.3, 'Filtros': 1.2, 'Lubricantes': 3.6, 'Luces': 1.0, 'Espejos y manillar': .45, 'Cables': .8, 'Motor': .28, 'Accesorios': .42}
PROV = {'Proveedor Norte': 6, 'Proveedor Sur': 12, 'Importador del Plata': 35}
productos, P = [], {}
n = 0
for rub, ms in MED.items():
    lo, hi = COS[rub]; prov = R.choices(list(PROV), [4, 4, 3])[0]
    for i, med in enumerate(ms):
        n += 1; cod = f'R{n:03d}'
        nom = {'Cubiertas': 'Cubierta ', 'Cámaras': 'Cámara ', 'Cadenas': 'Cadena ', 'Baterías': 'Batería 12 V ', 'Bujías': 'Bujía ', 'Filtros': 'Filtro '}.get(rub, '') + med
        c = round(lo + (hi - lo) * (R.random() * .6 + .4 * i / max(1, len(ms) - 1)))
        clase = R.choices('ABCD', [15, 27, 26, 32])[0]                       # A vuela, B sale, C cada tanto, D casi nunca
        dm = DEM[rub] * {'A': 1.0, 'B': .30, 'C': .055, 'D': .003}[clase] * R.uniform(.75, 1.3) * .95
        pv = prov if R.random() < .7 else R.choice(list(PROV))
        P[cod] = dict(c=c, dm=dm, clase=clase, lt=PROV[pv], rub=rub)
        productos.append((cod, nom, rub, pv, PROV[pv], c, round(c * R.uniform(1.42, 1.72) / 5) * 5))
guardar('crudo_productos', ['cod_producto', 'producto', 'rubro', 'proveedor', 'dias_de_entrega', 'costo', 'precio'], productos)
mov, nid = [], 0
fecha = lambda d: d.isoformat() if R.random() < .95 else d.strftime('%d/%m/%Y')
TIPO = {'Venta': ['Venta', 'VENTA', 'venta '], 'Compra': ['Compra', 'COMPRA', 'compra'], 'Stock inicial': ['Stock inicial'], 'Ajuste': ['Ajuste', 'AJUSTE']}


def anotar(d, cod, tipo, q):
    global nid
    nid += 1; mov.append([nid, fecha(d), cod.lower() if R.random() < .015 else cod, R.choice(TIPO[tipo]), q])


st, viene = {}, []
lote = {'A': 30, 'B': 55, 'C': 330, 'D': 260}                                 # el dueño compra por lote y por costumbre: a lo que no sale le sobra
for cod, p in P.items():
    st[cod] = max({'A': 6, 'B': 5, 'C': 8, 'D': 7}[p['clase']] if p['c'] < 1500 else 4, round(p['dm'] * lote[p['clase']] * R.uniform(.7, 1.3)))
    if p['clase'] == 'D' and R.random() < .6: st[cod] = round(st[cod] * R.uniform(1.5, 2.8)) + 1
    anotar(INI, cod, 'Stock inicial', st[cod])
MESF = {12: 1.12, 1: 1.05, 2: 1.0, 3: 1.0, 4: .96, 5: .92, 6: .88, 7: .90, 8: .95, 9: 1.02, 10: 1.08, 11: 1.12}


def poisson(l):
    x, p, u = 0, math.exp(-l), R.random(); s = p
    while u > s: x += 1; p *= l / x; s += p
    return x


pedido = {}
d = INI
while d <= FIN:
    if d.weekday() != 6:
        for cod, q in [v[1:] for v in viene if v[0] == d]: st[cod] += q; anotar(d, cod, 'Compra', q); pedido.pop(cod, None)
        viene = [v for v in viene if v[0] != d]
        for cod, p in P.items():
            q = min(st[cod], poisson(p['dm'] * MESF[d.month] * (1.25 if d.weekday() == 5 else .95)))
            if q: st[cod] -= q; anotar(d, cod, 'Venta', q)
            # se pide recién cuando casi no queda, y siempre la misma cantidad
            if p['clase'] in 'AB' and cod not in pedido and st[cod] <= p['dm'] * p['lt'] * (.8 if p['clase'] == 'A' else 1.1) + 1:
                llega = d + timedelta(p['lt'] + R.choice([0, 1, 2, 4]))
                while llega.weekday() == 6: llega += timedelta(1)
                pedido[cod] = 1; viene.append((llega, cod, max(4, round(p['dm'] * lote[p['clase']]))))
        if d.day == 12 and d.month in (2, 4, 6, 8, 10):                     # «aproveché el precio por cantidad»
            for cod in R.sample([k for k in P if P[k]['clase'] in 'CD' and P[k]['c'] < 2000], 13):
                q = R.choice([6, 8, 10, 12]); st[cod] += q; anotar(d, cod, 'Compra', q)
    d += timedelta(1)
conteo = []
for cod in P:                                                                # conteo físico del cierre: casi todo coincide
    falta = R.choice([1, 1, 2, 3]) if R.random() < .09 and st[cod] > 4 else 0
    conteo.append((cod, FIN.isoformat(), st[cod] - falta))
guardar('crudo_conteo', ['cod_producto', 'fecha', 'contado'], conteo)
corte = next(i for i, m in enumerate(mov) if m[1] == '2026-05-14')
rep = [m[:] for m in mov if m[1] == '2026-05-13']                             # un día exportado dos veces
mov = mov[:corte] + rep + mov[corte:] + [[nid + 1 + i, '2026-09-0%d' % (i + 1), 'PRUEBA', 'Venta', 1] for i in range(5)]
guardar('crudo_movimientos', ['id_movimiento', 'fecha', 'cod_producto', 'tipo', 'cantidad'], mov)
print(len(productos), 'productos,', len(mov), 'movimientos')
