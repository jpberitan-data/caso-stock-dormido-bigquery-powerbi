"""Recalcula las cifras principales desde los archivos crudos, sin SQL, y las compara con resultados/*.csv.

Uso:  python3 scripts/comprobar.py
"""
import csv, math, os
from collections import defaultdict as dd
from datetime import date, datetime, timedelta

B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
leer = lambda n: list(csv.DictReader(open(f'{B}/{n}.csv', encoding='utf-8')))
crudo = lambda n: leer('datos/crudo/crudo_' + n)
fe = lambda s: datetime.strptime(s, '%Y-%m-%d' if s[4] == '-' else '%d/%m/%Y').date()
INI, FIN = date(2025, 12, 1), date(2026, 11, 30)
prod = {p['cod_producto']: p for p in crudo('productos')}
vistos, mov = set(), dd(lambda: dd(int)); ven = dd(lambda: dd(int))
for m in crudo('movimientos'):
    c = m['cod_producto'].strip().upper()
    if c == 'PRUEBA' or m['id_movimiento'] in vistos: continue
    vistos.add(m['id_movimiento']); q = int(m['cantidad']); t = m['tipo'].strip().lower()
    mov[c][fe(m['fecha'])] += -q if t == 'venta' else q
    if t == 'venta': ven[c][fe(m['fecha'])] += q
R = {}
for c, p in prod.items():
    s = 0; con = sin_ = v = v180 = 0; d = INI
    while d <= FIN:
        if d.weekday() != 6:
            s += mov[c][d]; x = ven[c][d]; v += x; v180 += x if d > FIN - timedelta(180) else 0
            if s > 0 or x > 0: con += 1
            else: sin_ += 1
        d += timedelta(1)
    co, pr = int(p['costo']), int(p['precio']); ri = v / con if con else 0
    sit = 'Sin stock' if s == 0 else 'Dormido' if v180 == 0 else 'De más' if s >= ri * 26 * 6 else 'Se mueve'
    lt = int(p['dias_de_entrega']); r_ = lambda x: math.ceil(round(x, 9))
    pide = v180 > 0 and ri * 26 >= 1 and s <= r_(ri * (lt * 6 / 7 + 6))
    R[c] = dict(sit=sit, s=s, plata=s * co, venta=v * pr, perdida=round(sin_ * ri * (pr - co)), sin_=sin_, prov=p['proveedor'], nom=p['producto'], comprar=max(0, r_(ri * (lt * 6 / 7 + 32)) - s) if pide else 0, co=co)
mal = 0


def igual(que, a, b, tol=.006):
    global mal
    ok = abs(float(a) - float(b)) <= tol; mal += not ok; print('  ok ' if ok else ' MAL ', que, a if ok else f'{a} contra {b}')


for r in leer('resultados/03_foto_del_cierre'):
    g = [x for x in R.values() if x['sit'] == r['situacion']]
    igual(r['situacion'] + ', productos', len(g), r['productos']); igual(r['situacion'] + ', plata', sum(x['plata'] for x in g), r['plata']); igual(r['situacion'] + ', venta', sum(x['venta'] for x in g), r['venta_12m'])
nom = {x['nom']: x for x in R.values()}
for r in leer('resultados/05_lo_que_falta')[:10]: igual(r['producto'] + ', días sin stock', nom[r['producto']]['sin_'], r['dias_sin_stock']); igual(r['producto'] + ', ganancia que se fue', nom[r['producto']]['perdida'], r['ganancia_perdida'], 1)
for r in leer('resultados/07_que_comprar'): igual('Pedido a ' + r['proveedor'], sum(x['comprar'] * x['co'] for x in R.values() if x['prov'] == r['proveedor']), r['plata'])
print(len(R), 'productos,', len(vistos), 'movimientos'); print('Todo coincide' if not mal else f'{mal} diferencias'); raise SystemExit(bool(mal))
