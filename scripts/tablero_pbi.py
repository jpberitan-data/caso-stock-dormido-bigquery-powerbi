"""Piezas comunes para armar un proyecto de Power BI (.pbip) con la marca, leyendo las tablas de BigQuery.

No se corre solo: lo usa armar_powerbi.py, que define las tablas, las medidas y las páginas de cada caso. Necesita Pillow.
"""
import hashlib, json, os, re, shutil, uuid
from PIL import Image, ImageDraw, ImageFont

B = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PROYECTO = os.environ.get('PROYECTO_BIGQUERY', 'tu-proyecto')                  # el id del proyecto de Google Cloud donde están las tablas
X, AN, MENU = 204, 1052, 184
MEDIO = (AN - 3 * 12) / 4
ESQ = 'https://developer.microsoft.com/json-schemas/fabric'
S = f'{ESQ}/item/report'
TXT, NUM, INT, DATE, LOG = 'type text', 'type number', 'Int64.Type', 'type date', 'type logical'
SQL = {TXT: 'string', NUM: 'double', INT: 'int64', DATE: 'dateTime', LOG: 'boolean'}
PESO, PESO1, N0, N1, PCT1, PCT, PCT0 = '\\$ #,0;-\\$ #,0;\\$ 0', '\\$ #,0.0', '#,0', '#,0.0', '0.0%', '+0.0%;-0.0%;0.0%', '0%'
VERDE, ORO, GRIS, ARENA, BRONCE, VERDE2, ROJO, TINTA = '#0F3828', '#C7AB6E', '#757566', '#E3D5BA', '#8C7440', '#1D5A41', '#A63A2B', '#042315'
COLS, M, TABLAS, RELS, SPEC, Z, SIN_FILTRO, STRIPES, OSC = set(), [], [], [], [], {}, {}, {}, {}


def iniciar(nombre, dataset, negocio, paginas):
    global NAME, DATASET, NEGOCIO, PAG, OUT, SM, RP
    NAME, DATASET, NEGOCIO, PAG = nombre, dataset, negocio, paginas
    OUT = f'{B}/powerbi'; SM = f'{OUT}/{NAME}.SemanticModel'; RP = f'{OUT}/{NAME}.Report'
    for d in (SM, RP): shutil.rmtree(d, ignore_errors=True)


g = lambda *k: str(uuid.uuid5(uuid.NAMESPACE_URL, NAME + '/' + '/'.join(k)))   # ids fijos: volver a correrlo no cambia nada
hx = lambda s: hashlib.md5(s.encode()).hexdigest()[:20]


def w(path, txt):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write(txt)


wj = lambda path, obj: w(path, json.dumps(obj, ensure_ascii=False, indent=2) + '\n')

# ---------------------------------------------------------------- modelo


def col(t, name, dtype, src=None, fmt=None, hidden=False, sortby=None, calc=False, key=False):
    COLS.add((t, name))
    s = f"\tcolumn '{name}'\n\t\tdataType: {dtype}\n" + ('\t\tisKey\n' if key else '') + ('\t\tisHidden\n' if hidden else '') + (f'\t\tformatString: {fmt}\n' if fmt else '')
    s += f'\t\tlineageTag: {g(t, name)}\n\t\tsummarizeBy: none\n' + ('\t\tisNameInferred\n' if calc else '') + f'\t\tsourceColumn: {src or name}\n' + (f"\t\tsortByColumn: '{sortby}'\n" if sortby else '')
    return s + '\n\t\tannotation SummarizationSetBy = Automatic\n\n'


def tabla(name, body, extra=''):
    TABLAS.append(name); w(f'{SM}/definition/tables/{name}.tmdl', f"table {name}\n{extra}\tlineageTag: {g(name)}\n\n" + body)


def bq(name, origen, cols, hidden=(), orden={}):
    """Una tabla del modelo que lee una tabla de BigQuery: se elige qué columnas trae y con qué tipo."""
    body = ''.join(col(name, c, SQL[t], fmt='Short Date' if t == DATE else None, hidden=c in hidden, sortby=orden.get(c)) for c, t in cols)
    tl = ', '.join('{"%s", %s}' % c for c in cols); cl = ', '.join(f'"{c}"' for c, _ in cols)
    lines = ['let', '    Origen = GoogleBigQuery.Database([BillingProject = Proyecto]),', '    Base = Origen{[Name = Proyecto]}[Data],', f'    Esquema = Base{{[Name = "{DATASET}", Kind = "Schema"]}}[Data],',
             f'    Tabla = Esquema{{[Name = "{origen}", Kind = "Table"]}}[Data],', f'    Columnas = Table.SelectColumns(Tabla, {{{cl}}}),', f'    Tipos = Table.TransformColumnTypes(Columnas, {{{tl}}})', 'in', '    Tipos']
    tabla(name, body + f"\tpartition {name} = m\n\t\tmode: import\n\t\tsource =\n" + ''.join(f'\t\t\t\t{l}\n' for l in lines) + '\n\tannotation PBI_ResultType = Table\n\n')


def calendario(ini, fin):
    cal = f'''ADDCOLUMNS (
    CALENDAR ( DATE ( {ini} ), DATE ( {fin} ) ),
    "AñoMesNum", YEAR ( [Date] ) * 100 + MONTH ( [Date] ),
    "Mes", SWITCH ( MONTH ( [Date] ), 1, "ene", 2, "feb", 3, "mar", 4, "abr", 5, "may", 6, "jun", 7, "jul", 8, "ago", 9, "sep", 10, "oct", 11, "nov", 12, "dic" ) & " " & RIGHT ( YEAR ( [Date] ), 2 ),
    "DiaNum", WEEKDAY ( [Date], 2 ),
    "Día", SWITCH ( WEEKDAY ( [Date], 2 ), 1, "lunes", 2, "martes", 3, "miércoles", 4, "jueves", 5, "viernes", 6, "sábado", 7, "domingo" )
)'''
    c = lambda n, t, **k: col('Calendario', n, t, f'[{n}]', calc=True, **k)
    tabla('Calendario', c('Date', 'dateTime', fmt='Short Date', key=True) + c('AñoMesNum', 'int64', hidden=True) + c('Mes', 'string', sortby='AñoMesNum') + c('DiaNum', 'int64', hidden=True) + c('Día', 'string', sortby='DiaNum')
          + "\tpartition Calendario = calculated\n\t\tmode: import\n\t\tsource =\n" + ''.join(f'\t\t\t\t{l}\n' for l in cal.split('\n')) + '\n', '\tdataCategory: Time\n')


def lista(name, campo, filas):
    """Tabla chica escrita a mano: opciones de una perilla o pasos de una cascada. filas: (texto, número)"""
    d = ', '.join('{ "%s", %s }' % f for f in filas)
    tabla(name, col(name, campo, 'string', f'[{campo}]', calc=True, sortby='Valor') + col(name, 'Valor', 'int64', '[Valor]', calc=True, hidden=True)
          + f'\tpartition {name} = calculated\n\t\tmode: import\n\t\tsource = DATATABLE ( "{campo}", STRING, "Valor", INTEGER, {{ {d} }} )\n\n')


MSQL = {}


def m(name, folder, fmt, dax, desc='', sql=None):
    """sql: la misma cuenta escrita en SQL, como referencia para controlar la medida. No va al tablero."""
    dax = re.sub(r', "([#0$.,;%+\\\- dmy/]+)" \)', r', "\1", "es-ES" )', dax)     # un modelo creado en la web queda en inglés: así los textos llevan siempre punto de mil y coma decimal
    M.append((name, folder, fmt, dax.strip('\n'), desc)); MSQL[name] = sql


def cero(*nombres):
    """Para las tarjetas: con una combinación de filtros sin casos muestra 0, no «(En blanco)».
    Va aparte de la medida original para no sumar filas en cero a las tablas y los gráficos"""
    for n in nombres:
        fmt = next(x[2] for x in M if x[0] == n)
        m(f'{n} (o cero)', 'Tarjetas', fmt, f'COALESCE ( [{n}], 0 )', '', MSQL[n])


def o_texto(n, vacio, antes=None):
    """Para las tarjetas de promedios y porcentajes: sin casos, un 0 mentiría. Dice por qué no hay dato.
    antes: la medida que define si hay casos, cuando un vacío de n sí quiere decir cero"""
    fmt = next(x[2] for x in M if x[0] == n).replace('\\', '')
    if '$' in fmt and ';' not in fmt: fmt = f'{fmt};-{fmt};{fmt}'
    valor = f'COALESCE ( [{n}], 0 )' if antes else f'[{n}]'
    m(f'{n} (tarjeta)', 'Tarjetas', None, f'IF ( ISBLANK ( [{antes or n}] ), "{vacio}", FORMAT ( {valor}, "{fmt}" ) )', '', ('como', n))


def cerrar_modelo(relaciones):
    NM = {x[0] for x in M}; assert len(NM) == len(M)
    mb = ''
    for n, folder, fmt, dax, desc in M:
        ls = dax.split('\n')
        mb += (f'\t/// {desc}\n' if desc else '') + (f"\tmeasure '{n}' = {ls[0]}\n" if len(ls) == 1 else f"\tmeasure '{n}' =\n" + ''.join(f'\t\t\t{l}\n' for l in ls))
        mb += (f'\t\tformatString: {fmt}\n' if fmt else '') + f'\t\tdisplayFolder: {folder}\n\t\tlineageTag: {g("medida", n)}\n\n'
    tabla('Medidas', mb + col('Medidas', 'Columna', 'int64', '[x]', calc=True, hidden=True) + '\tpartition Medidas = calculated\n\t\tmode: import\n\t\tsource = ROW ( "x", 0 )\n\n')
    w(f'{SM}/definition/relationships.tmdl', ''.join(f"relationship {g('rel', a, b)}\n\tfromColumn: {a}.{b}\n\ttoColumn: {c}.{d}\n\n" for a, b, c, d in relaciones))
    RELS.extend(relaciones)
    plat = lambda t: {"$schema": f"{ESQ}/gitIntegration/platformProperties/2.0.0/schema.json", "metadata": {"type": t, "displayName": NAME}, "config": {"version": "2.0", "logicalId": g(t)}}
    wj(f'{SM}/definition.pbism', {"$schema": f"{ESQ}/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {}})
    wj(f'{SM}/.platform', plat('SemanticModel'))
    w(f'{SM}/definition/database.tmdl', 'database\n\tcompatibilityLevel: 1567\n\n')
    w(f'{SM}/definition/model.tmdl', 'model Model\n\tculture: es-ES\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: es-UY\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n' + ''.join(f'ref table {t}\n' for t in TABLAS) + '\n')
    w(f'{SM}/definition/expressions.tmdl', f'expression Proyecto = "{PROYECTO}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n\tlineageTag: {g("param")}\n\n\tannotation PBI_NavigationStepName = Navegación\n\n\tannotation PBI_ResultType = Text\n\n')
    wj(f'{RP}/definition.pbir', {"$schema": f"{S}/definitionProperties/1.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    wj(f'{RP}/.platform', plat('Report'))
    wj(f'{RP}/definition/version.json', {"$schema": f"{S}/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    wj(f'{RP}/StaticResources/RegisteredResources/TemaBeritan.json', TEMA)
    wj(f'{RP}/StaticResources/SharedResources/BaseThemes/CY24SU06.json', TEMA)


# ---------------------------------------------------------------- informe
# Roboto se ve solo donde está instalada. La lista de respaldo evita que Power BI caiga en una letra con serifa.
ROBOTO = "Roboto, 'Segoe UI', wf_segoe-ui_normal, helvetica, arial, sans-serif"
sol = lambda c: {"solid": {"color": c}}
eje = {"labelColor": sol('#4F5E55'), "fontFamily": ROBOTO, "fontSize": 10}
tab = {"columnHeaders": [{"fontColor": sol('#4F5E55'), "backColor": sol('#FFFFFF'), "fontFamily": ROBOTO, "fontSize": 10}], "values": [{"fontFamily": ROBOTO, "fontSize": 10, "fontColorPrimary": sol(TINTA), "backColorPrimary": sol('#FFFFFF'), "backColorSecondary": sol('#FFFFFF')}],
       "grid": [{"gridHorizontalColor": sol('#EADFCB'), "gridVertical": False, "rowPadding": 4}], "total": [{"fontFamily": ROBOTO, "bold": True, "fontColor": sol(TINTA), "backColor": sol('#FFFFFF')}]}
TEMA = {"name": "TemaBeritan", "dataColors": [VERDE, ORO, GRIS, ARENA, BRONCE, VERDE2, ROJO, TINTA],
        "foreground": TINTA, "foregroundNeutralSecondary": "#4F5E55", "background": "#FFFFFF", "backgroundLight": "#FFFAF4", "backgroundNeutral": "#EADFCB", "tableAccent": ORO, "good": "#1B6B45", "neutral": ORO, "bad": ROJO,
        "textClasses": {"callout": {"fontFace": ROBOTO, "fontSize": 24, "color": TINTA}, "title": {"fontFace": ROBOTO, "fontSize": 11, "color": TINTA}, "header": {"fontFace": ROBOTO, "fontSize": 11, "color": TINTA}, "label": {"fontFace": ROBOTO, "fontSize": 10, "color": "#4F5E55"}},
        "visualStyles": {"*": {"*": {"background": [{"show": True, "color": sol('#FFFFFF'), "transparency": 0}], "border": [{"show": True, "color": sol('#EADFCB'), "radius": 0, "width": 1}], "dropShadow": [{"show": False}],
                                     "title": [{"show": True, "fontFamily": ROBOTO, "fontSize": 11, "bold": True, "fontColor": sol(TINTA)}], "categoryAxis": [dict(eje, gridlineShow=False)], "valueAxis": [dict(eje, showAxisTitle=False, gridlineColor=sol('#EADFCB'))],
                                     "legend": [{"labelColor": sol('#4F5E55'), "fontFamily": ROBOTO, "position": "Top", "showTitle": False}]}},
                         "tableEx": {"*": tab}, "pivotTable": {"*": dict(tab, rowHeaders=[{"fontFamily": ROBOTO, "fontColor": sol(TINTA)}])}}}
L = lambda v: {"expr": {"Literal": {"Value": v}}}
T = lambda s: L("'" + s.replace("'", "''") + "'")
C = lambda c: {"solid": {"color": T(c)}}
SI, NO = L('true'), L('false')
P = lambda **k: [{"properties": k}]


def FM(p): assert p in {x[0] for x in M}, p; return {"Measure": {"Expression": {"SourceRef": {"Entity": "Medidas"}}, "Property": p}}
def FC(t, p): assert (t, p) in COLS, (t, p); return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": p}}


def proj(f, nombre=None):
    k = next(iter(f)); r = {"field": f, "queryRef": f"{f[k]['Expression']['SourceRef']['Entity']}.{f[k]['Property']}", "nativeQueryRef": f[k]['Property']}
    return dict(r, displayName=nombre) if nombre else r


def condicion(t, c, valores):
    return {"Version": 2, "From": [{"Name": "t", "Entity": t, "Type": 0}], "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": c}}], "Values": [[{"Literal": {"Value": f"'{v}'"}}] for v in valores]}}}]}


fijo = lambda n, t, c, valores: {"name": hx(n + c), "field": FC(t, c), "type": "Categorical", "filter": condicion(t, c, valores), "howCreated": "User"}


def positivo(n, t, c):
    return {"name": hx(n + c), "field": FC(t, c), "type": "Advanced", "howCreated": "User", "filter": {"Version": 2, "From": [{"Name": "t", "Entity": t, "Type": 0}],
            "Where": [{"Condition": {"Comparison": {"ComparisonKind": 1, "Left": {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": c}}, "Right": {"Literal": {"Value": "0L"}}}}}]}}


def vis(pag, key, tipo, x, y, an, al, roles=None, title=None, sort=None, obj=None, alt=None, caja=True, cont=None, prev=None, solo=None, avanzado=None):
    """solo: (tabla, columna, valores) deja fijo un filtro en ese gráfico. prev: detalles para dibujar una vista previa fuera de Power BI; no van al tablero"""
    Z[pag] = Z.get(pag, 0) + 1
    v = {"visualType": tipo}
    if roles:
        roles = {r: [f if isinstance(f, tuple) else (f,) for f in fs] for r, fs in roles.items()}
        nq = [f[0][next(iter(f[0]))]['Property'] for fs in roles.values() for f in fs]
        assert len({n.lower() for n in nq}) == len(nq), (pag, key, nq)          # con un nombre repetido Power BI web no dibuja el gráfico
        v["query"] = {"queryState": {r: {"projections": [proj(*f) for f in fs]} for r, fs in roles.items()}}
        if sort:
            assert sort[0] in [f[0] for fs in roles.values() for f in fs], (pag, key, 'ordena por un campo que no está en el gráfico')
            v["query"]["sortDefinition"] = {"sort": [{"field": sort[0], "direction": sort[1]}], "isDefaultSort": True}
    if tipo in ('tableEx', 'pivotTable'):   # las columnas usan todo el ancho del cuadro
        obj = dict(obj or {}); ch = obj.get("columnHeaders") or P()
        obj["columnHeaders"] = [dict(ch[0], properties=dict(ch[0]["properties"], columnAdjustment=T('growToFit'), **({'alignment': T('Right')} if tipo == 'pivotTable' else {})))]
    if obj: v["objects"] = obj
    co = {"general": P(altText=T(alt or title or key), keepLayerOrder=SI)}   # sin esto, al tocar una tarjeta pasa al frente y tapa su línea chica
    co["title"] = P(show=SI, text=T(title)) if title else P(show=NO)
    if not caja: co.update({k: P(show=NO) for k in ('background', 'border', 'dropShadow')})
    v["visualContainerObjects"] = dict(co, **(cont or {}))
    if tipo not in ('textbox', 'actionButton'): v["drillFilterOtherVisuals"] = True
    n = hx(pag + key)
    wj(f'{RP}/definition/pages/{hx(pag)}/visuals/{n}/visual.json', {"$schema": f"{S}/definition/visualContainer/2.0.0/schema.json", "name": n,
       "position": {"x": x, "y": y, "z": Z[pag], "width": an, "height": al, "tabOrder": Z[pag]}, "visual": v, **({"filterConfig": {"filters": [fijo(n, *solo)] if solo else [positivo(n, *avanzado)]}} if solo or avanzado else {})})
    if solo: prev = dict(prev or {}, donde=f'"{solo[1]}" IN (' + ', '.join(f"'{x}'" for x in solo[2]) + ')')
    SPEC.append(dict(pag=pag, key=key, tipo=tipo, x=x, y=y, w=an, h=al, roles=roles or {}, title=title, sort=sort, obj=obj or {}, caja=caja, prev=prev or {}))


def texto(pag, key, x, y, an, al, parrafos, cont=None):
    parrafos = [[(re.sub(r'(\d) (mil|millones)\b', '\\1\u00a0\\2', r[0].replace('$ ', '$\u00a0')), *r[1:]) for r in p] for p in parrafos]   # que el signo no quede separado del número
    est = lambda t, tam, c, neg: {"value": t, "textStyle": {"fontFamily": ROBOTO, "fontSize": tam, "color": c, **({"fontWeight": "bold"} if neg else {})}}
    vis(pag, key, 'textbox', x, y, an, al, obj={"general": [{"properties": {"paragraphs": [{"textRuns": [est(*r) for r in p]} for p in parrafos]}}]}, alt=' '.join(r[0] for p in parrafos for r in p), caja=False, cont=cont, prev=dict(par=parrafos))


def tarjeta(pag, key, x, y, an, titulo, medida, base=None, al=100):
    """Número grande con una línea chica abajo: base es la medida que da el texto; su color sale de «Color <base>» si existe"""
    STRIPES.setdefault(pag, []).append((x, y, an))
    vis(pag, key, 'card', x, y, an, al, roles={"Values": [FM(medida)]}, title=titulo, obj={"labels": P(fontSize=L('22D'), color=C(TINTA), labelDisplayUnits=L('1D')), "categoryLabels": P(show=NO)}, cont={"padding": P(bottom=L('26D'))} if base else None)
    if base:
        c = base.replace('Texto', 'Color', 1); hay = c in {x[0] for x in M}
        vis(pag, key + 'd', 'card', x + 6, y + al - 32, an - 12, 28, roles={"Values": [FM(base)]}, alt=f'Detalle de {titulo}', caja=False, prev=dict(color=c if hay else None, chica=True),
            obj={"labels": P(fontSize=L('10D'), color={"solid": {"color": {"expr": FM(c)}}} if hay else C('#4F5E55')), "categoryLabels": P(show=NO)})


def elegido(t, c, valor):
    """La opción con la que abre un filtro"""
    return [{"properties": {"filter": {"filter": condicion(t, c, [valor])}}}]


def filtro(pag, x, y, an, t, c, n, valor=None, al=62, mayor=None, solo=None):
    """mayor: (tabla, columna): el filtro ofrece solo las opciones donde esa columna es mayor que cero. solo: lista de opciones que ofrece"""
    obj = {"data": P(mode=T('Dropdown')), "header": P(show=SI, text=T(n), textSize=L('10D')), "selection": P(singleSelect=NO) if valor is None else P(singleSelect=SI, strictSingleSelect=SI)}   # con una sola opción siempre elegida
    if valor: obj["general"] = elegido(t, c, valor)
    vis(pag, 'f' + c, 'slicer', x, y, an, al, roles={"Values": [FC(t, c)]}, alt=f'Filtro por {n.lower()}', obj=obj, prev=dict(nombre=n, valor=valor, campo=(t, c)), avanzado=mayor, solo=solo and (t, c, solo))


def filtros(pag, cs, x=X, y=84, an=188):
    for i, (t, c, n, *v) in enumerate(cs): filtro(pag, x + i * (an + 12), y, an, t, c, n, solo=v[0] if v else None)


def no_filtra(pag, desde, *hacia):
    L_ = SIN_FILTRO.setdefault(pag, []); L_.extend((desde, h) for h in hacia if (desde, h) not in L_)


def solo_filtros(pag, *desde):
    """En esta página se filtra con los desplegables: tocar un gráfico no cambia a los demás.
    Es para las páginas donde unos cuadros seguirían el clic y otros no. desde: solo esos gráficos"""
    con_datos = [s for s in SPEC if s['pag'] == pag and s['roles']]
    for a in con_datos:
        if a['tipo'] not in ('card', 'slicer') and (not desde or a['key'] in desde): no_filtra(pag, a['key'], *[b['key'] for b in con_datos if b is not a])


def encabezados(subtitulos):
    for pid, nom, tit in PAG:
        texto(pid, 'titulo', X - 6, 2, 880, 48, [[(tit, '20pt', TINTA, True)]], cont={"padding": P(top=L('0D'), bottom=L('0D'))})   # sin margen: si no, aparece una barra de desplazamiento
        texto(pid, 'sub', X - 6, 48, 1060, 32, [[(subtitulos[pid], '10pt', '#4F5E55', False)]])
        for i, (q, n2, _) in enumerate(PAG):     # el menú está dibujado en el fondo; encima van botones transparentes
            vis(pid, 'ir' + q, 'actionButton', 12, 92 + i * 46, 160, 40, alt=f'Ir a la página {n2}', caja=False,
                obj={"icon": [{"properties": {"shapeType": T('blank')}, "selector": {"id": "default"}}], "outline": P(show=NO), "fill": P(show=NO), "text": P(show=NO)},
                cont={"visualLink": P(show=SI, type=T('PageNavigation'), navigationSection=T(hx(q)))})


color = lambda k, c: {"properties": {"fill": C(c)}, "selector": {"metadata": 'Medidas.' + k}}


def color_de(t, c, valor, tono):
    """Color fijo para una categoría de la leyenda"""
    return {"properties": {"fill": C(tono)}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": FC(t, c), "Right": {"Literal": {"Value": f"'{valor}'"}}}}}]}}


def anchos(pares): return {"columnHeaders": P(autoSizeColumnWidth=NO), "columnWidth": [{"properties": {"value": L(f'{a}D')}, "selector": {"metadata": q}} for q, a in pares]}


ROTULOS = P(show=SI, labelDisplayUnits=L('1D'))
BARRAS = {"labels": ROTULOS, "valueAxis": P(show=NO), "categoryAxis": P(showAxisTitle=NO, maxMarginFactor=L('50L'))}   # hasta la mitad del ancho para los nombres: con el valor de fábrica salen cortados


def celdas(medida, fondo, letra):
    return [{"properties": {"backColor": {"solid": {"color": {"expr": FM(fondo)}}}, "fontColor": {"solid": {"color": {"expr": FM(letra)}}}}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": f"Medidas.{medida}"}}]


def panel(pag, x, y, an, al, titulo, parrafos):
    """Recuadro verde con la conclusión; el color se dibuja en el fondo"""
    OSC.setdefault(pag, []).append((x, y, an, al))
    texto(pag, f'panel{x}{y}', x + 12, y + 6, an - 20, al - 10, [[(titulo, '12pt', ORO, True)]] + [[(p, '11pt', '#FFFAF4', False)] for p in parrafos])


def letra(peso, tam):
    f = ImageFont.truetype(f'{B}/marca/roboto.ttf', int(tam * 2))
    f.set_variation_by_axes([peso if b'eight' in a['name'] else 100 for a in f.get_variation_axes()]); return f


def cerrar_informe():
    for pid, nom, _ in PAG:
        im = Image.new('RGB', (2560, 1440), '#FFFAF4'); d = ImageDraw.Draw(im)
        ini, med, fin = (29, 53, 39), (12, 42, 27), (4, 35, 21)
        for y in range(1440):
            t = y / 1439; a_, b_, u = (ini, med, t / .45) if t < .45 else (med, fin, (t - .45) / .55)
            d.line((0, y, MENU * 2, y), fill=tuple(int(a_[k] + (b_[k] - a_[k]) * u) for k in range(3)))
        d.rectangle((0, 0, 2560, 7), fill=ORO)
        lg = Image.open(f'{B}/marca/logo.png').convert('RGBA'); lg = lg.resize((round(lg.width * 72 / lg.height), 72), Image.LANCZOS); im.paste(lg, (36, 40), lg)
        d.text((92, 40), 'Juan Pablo Beritán', font=letra(700, 11.5), fill='#FFFAF4'); d.text((92, 72), 'Datos para negocios', font=letra(400, 10), fill=ARENA)
        for i, (q, n2, _) in enumerate(PAG):
            x0, y0, x1, y1 = 24, 184 + i * 92, 344, 264 + i * 92
            if q == pid: d.polygon([(x0, y0), (x1 - 18, y0), (x1, y0 + 18), (x1, y1), (x0, y1)], fill=ORO)
            d.text((x0 + 24, y0 + 22), n2, font=letra(700 if q == pid else 500, 13), fill=TINTA if q == pid else ARENA)
        for i, t in enumerate((NEGOCIO + ':', 'los datos se crearon', 'para este caso.')): d.text((36, 1330 + i * 30), t, font=letra(400, 10), fill=ARENA)
        f = letra(500, 10.5); an = d.textlength(NEGOCIO, font=f) + 44; x1 = (X + AN) * 2                       # cartel de negocio inventado, a la vista
        d.polygon([(x1 - an, 30), (x1 - 16, 30), (x1, 46), (x1, 80), (x1 - an, 80)], fill=ARENA); d.text((x1 - an + 20, 42), NEGOCIO, font=f, fill=TINTA)
        for x, y, a_ in STRIPES.get(pid, []): d.rectangle((x * 2, y * 2 - 7, (x + a_) * 2, y * 2 + 2), fill=ORO)
        for x, y, a_, h in OSC.get(pid, []): d.rectangle((x * 2, y * 2, (x + a_) * 2, (y + h) * 2), fill=VERDE); d.rectangle((x * 2, y * 2, x * 2 + 8, (y + h) * 2), fill=ORO)
        im.save(f'{RP}/StaticResources/RegisteredResources/fondo-{pid}.png', optimize=True)
        img = {"name": T(f'fondo-{pid}.png'), "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": f'fondo-{pid}.png'}}}, "scaling": T('Fit')}
        pg = {"$schema": f"{S}/definition/page/2.0.0/schema.json", "name": hx(pid), "displayName": nom, "displayOption": "FitToPage", "height": 720, "width": 1280, "objects": {"background": P(image={"image": img}, transparency=L('0D'))}}
        if pid in SIN_FILTRO: pg["visualInteractions"] = [{"source": hx(pid + a), "target": hx(pid + b), "type": "NoFilter"} for a, b in SIN_FILTRO[pid]]
        wj(f'{RP}/definition/pages/{hx(pid)}/page.json', pg)
    wj(f'{RP}/definition/pages/pages.json', {"$schema": f"{S}/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": [hx(p[0]) for p in PAG], "activePageName": hx(PAG[0][0])})
    wj(f'{RP}/definition/report.json', {"$schema": f"{S}/definition/report/2.0.0/schema.json",
       "themeCollection": {"baseTheme": {"name": "CY24SU06", "reportVersionAtImport": "5.55", "type": "SharedResources"}, "customTheme": {"name": "TemaBeritan.json", "reportVersionAtImport": "5.55", "type": "RegisteredResources"}}, "resourcePackages": [{"name": "SharedResources", "type": "SharedResources", "items": [{"name": "CY24SU06", "path": "BaseThemes/CY24SU06.json", "type": "BaseTheme"}]},
       {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "TemaBeritan.json", "path": "TemaBeritan.json", "type": "CustomTheme"}] + [{"name": f'fondo-{p[0]}.png', "path": f'fondo-{p[0]}.png', "type": "Image"} for p in PAG]}],
       "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}})
    wj(f'{OUT}/{NAME}.pbip', {"$schema": f"{ESQ}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    print('powerbi/' + NAME + '.pbip:', len(M), 'medidas,', len(PAG), 'páginas,', sum(Z.values()), 'objetos')
