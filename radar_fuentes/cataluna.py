"""Cataluña: obra nueva terminada y primera ocupación, por parcela catastral.

Fuentes (Generalitat de Catalunya, datos abiertos, Socrata):
  * Cèdules d'habitabilitat (3pqu-s3ga): una cédula por vivienda. Un edificio
    nuevo aparece como varias viviendas que piden su PRIMERA cédula a la vez.
    Las renovaciones también llegan en bloque (caducan a los 15 años), así que
    se exige que las viviendas no hayan tenido nunca cédula, que la parcela no
    tuviera ninguna en los dos años anteriores (obra en curso) y que las
    primeras cédulas sean el grueso de las de esa ventana.
  * Certificats d'eficiència energètica (j6ii-t3w2): «Edificis acabats» por
    nueva construcción o gran rehabilitación, y reformas de bloques enteros.
    Se quedan fuera las viviendas unifamiliares sueltas.

Una fila por parcela (los 14 primeros caracteres de la referencia catastral):
id = 'cat-' + parcela.
"""
import collections, csv
from datetime import date, timedelta

from .comun import calle, fecha, fila, fmt, socrata_csv

CEDULAS = '3pqu-s3ga'
CEE = 'j6ii-t3w2'
FUENTE_CED = 'cédulas de habitabilidad de la Generalitat de Catalunya'
FUENTE_CEE = 'certificados energéticos de la Generalitat de Catalunya'
ENLACE_CED = 'https://analisi.transparenciacatalunya.cat/d/3pqu-s3ga'
ENLACE_CEE = 'https://analisi.transparenciacatalunya.cat/d/j6ii-t3w2'

MIN_VIVIENDAS = 4          # primeras cédulas en la ventana
VENTANA = timedelta(days=180)
SIN_ACTIVIDAD = timedelta(days=730)
PROPORCION = 0.7
SEL_CED = 'referencia_cadastral,tipusvia,nomvia,numinici,municipi,provincia,superficie_util,data_solicitud,data_resolucio,latitud,longitud'
SEL_CEE = ('num_cas,adre_a,numero,poblacio,nom_provincia,referencia_cadastral,metres_cadastre,any_construccio,us_edifici,'
           'motiu_de_la_certificacio,tipus_tramit,tipus_terciari,latitud,longitud,data_entrada')
FILTRO_CEE = ("((tipus_tramit = 'Edificis acabats' AND (motiu_de_la_certificacio like '%onstrucci%')) OR "
              "((motiu_de_la_certificacio like '%reformes%' OR motiu_de_la_certificacio like '%reformas%') AND "
              "(us_edifici like 'Bloc%' OR us_edifici like 'Bloque%')))")


def _prefijos(parcelas, lote=45):
    ps = sorted(parcelas)
    for i in range(0, len(ps), lote):
        yield ' OR '.join(f"starts_with(referencia_cadastral,'{p}')" for p in ps[i:i + lote])


# ------------------------------------------------------------------ descarga
class Api:
    """Lecturas a la API de la Generalitat (modo diario)."""

    def cedulas_desde(self, desde):
        return socrata_csv(CEDULAS, SEL_CED, f"data_solicitud >= '{desde.isoformat()}'")

    def cedulas_de(self, parcelas):
        out = collections.defaultdict(list)
        for w in _prefijos(parcelas):
            for x in socrata_csv(CEDULAS, SEL_CED, w):
                out[x['referencia_cadastral'][:14]].append(x)
        return out

    def cee_desde(self, desde):
        return socrata_csv(CEE, SEL_CEE, f"data_entrada >= '{desde.isoformat()}' AND {FILTRO_CEE}")

    def cee_de(self, parcelas):
        out = []
        for w in _prefijos(parcelas):
            out += socrata_csv(CEE, SEL_CEE, f'({w}) AND {FILTRO_CEE}')
        return out


class Local:
    """Ficheros descargados (carga inicial): cédulas recientes con todas sus
    columnas, historial de cédulas (referencia y fecha) y certificados."""

    def __init__(self, recientes, historial, cee):
        self.rec = list(csv.DictReader(open(recientes)))
        self.hist = historial
        self.cee = list(csv.DictReader(open(cee)))

    def cedulas_desde(self, desde):
        return [x for x in self.rec if x['data_solicitud'][:10] >= desde.isoformat()]

    def cedulas_de(self, parcelas):
        ps = set(parcelas)
        out = collections.defaultdict(list)
        for x in self.rec:
            if x['referencia_cadastral'][:14] in ps:
                out[x['referencia_cadastral'][:14]].append(x)
        for x in csv.DictReader(open(self.hist)):
            if x['referencia_cadastral'][:14] in ps:
                out[x['referencia_cadastral'][:14]].append(x)
        return out

    def cee_desde(self, desde):
        return [x for x in self.cee if x['data_entrada'][:10] >= desde.isoformat() and _cee_valido(x)]

    def cee_de(self, parcelas):
        ps = set(parcelas)
        return [x for x in self.cee if x['referencia_cadastral'][:14] in ps and _cee_valido(x)]


def _cee_valido(x):
    m = x['motiu_de_la_certificacio'].lower()
    nuevo = x['tipus_tramit'] == 'Edificis acabats' and 'onstrucci' in m
    reforma = ('reformes' in m or 'reformas' in m) and x['us_edifici'].startswith(('Bloc', 'Bloque'))
    return nuevo or reforma


# ------------------------------------------------------------------ señales
def primera_ocupacion(cedulas):
    """Ventana más reciente de primeras cédulas de una parcela, o None."""
    por_vivienda = {}
    for x in cedulas:
        rc, d = x['referencia_cadastral'], fecha(x['data_solicitud'])
        if len(rc) != 20 or not d:
            continue
        if rc not in por_vivienda or d < por_vivienda[rc][0]:
            por_vivienda[rc] = (d, x)
    todas = sorted(d for x in cedulas if (d := fecha(x['data_solicitud'])))
    primeras = sorted(por_vivienda.values(), key=lambda t: t[0])
    ds = [d for d, _ in primeras]
    mejor = None
    for i in range(len(ds)):
        j = i
        while j + 1 < len(ds) and ds[j + 1] - ds[i] <= VENTANA:
            j += 1
        if j - i + 1 < MIN_VIVIENDAS:
            continue
        ini = ds[i]
        antes = sum(1 for d in todas if ini - SIN_ACTIVIDAD <= d < ini)
        en_ventana = sum(1 for d in todas if ini <= d <= ini + VENTANA)
        if antes == 0 and (j - i + 1) / en_ventana >= PROPORCION:
            mejor = i       # nos quedamos con la ventana válida más reciente
    if mejor is None:
        return None
    ini = ds[mejor]
    sel = [x for d, x in primeras if ini <= d <= ini + VENTANA * 3]
    return {'inicio': ini, 'fin': max(fecha(x['data_solicitud']) for x in sel), 'filas': sel}


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _centro(filas, lat='latitud', lng='longitud'):
    ps = [(_num(x.get(lat)), _num(x.get(lng))) for x in filas]
    ps = [(a, b) for a, b in ps if a and b and 40 < a < 43.2 and -0.5 < b < 3.5]
    if not ps:
        return None, None
    return sum(a for a, _ in ps) / len(ps), sum(b for _, b in ps) / len(ps)


def _usos(cee):
    us = ' '.join(x['us_edifici'] + ' ' + (x.get('tipus_terciari') or '') for x in cee).lower()
    u = []
    if 'habitatge' in us or 'vivienda' in us or 'bloc' in us or 'bloque' in us:
        u.append('Residencial')
    if 'hotel' in us or 'hosped' in us or 'allotjament' in us:
        u.append('Hotelero')
    elif 'terciari' in us:
        u.append('Terciario')
    return u


def _cee_cuenta(cee):
    """Edificio de varios certificados, bloque o terciario (no una unifamiliar suelta)."""
    if len({x['num_cas'] for x in cee}) >= 2:
        return True
    return any(not x['us_edifici'].lower().startswith(('habitatge unifamiliar', 'vivienda unifamiliar')) for x in cee)


def construir(ced_por_parcela, cee_por_parcela, munis, desde):
    filas = []
    for p in sorted(set(ced_por_parcela) | set(cee_por_parcela)):
        po = primera_ocupacion(ced_por_parcela.get(p, []))
        if po and po['inicio'] < desde:
            po = None
        cee_hist = [x for x in cee_por_parcela.get(p, []) if fecha(x['data_entrada'])]
        cee = [x for x in cee_hist if fecha(x['data_entrada']) >= desde]          # los que definen la operación
        antiguos = [x for x in cee_hist if fecha(x['data_entrada']) < desde]      # antecedentes, solo en la cronología
        cee_nuevo = [x for x in cee if x['tipus_tramit'] == 'Edificis acabats']
        cee_reforma = [x for x in cee if x not in cee_nuevo]
        if not po and not (cee and _cee_cuenta(cee)):
            continue
        eventos = []
        if po:
            ref = po['filas']
            n = len(ref)
            via = ' '.join(t for t in (ref[0].get('tipusvia'), ref[0].get('nomvia'), ref[0].get('numinici')) if t).strip()
            muni_txt, prov = ref[0]['municipi'], ref[0]['provincia']
            lat, lng = _centro(ref)
            sup = sum(_num(x.get('superficie_util')) or 0 for x in ref) or None
            eventos.append({'fecha': po['inicio'], 'tramite': f'Primeras cédulas de habitabilidad solicitadas', 'organo': FUENTE_CED, 'url': ENLACE_CED})
            if po['fin'] > po['inicio']:
                eventos.append({'fecha': po['fin'], 'tramite': f'Cédulas de primera ocupación: {n} viviendas', 'organo': FUENTE_CED, 'url': ENLACE_CED})
        else:
            ref = cee
            via = ' '.join(t for t in (cee[0]['adre_a'], cee[0].get('numero')) if t).strip()
            muni_txt, prov = cee[0]['poblacio'], cee[0]['nom_provincia']
            lat, lng = _centro(cee)
            sup = sum(_num(x.get('metres_cadastre')) or 0 for x in cee) or None
        for x in cee + antiguos:
            nuevo = x['tipus_tramit'] == 'Edificis acabats'
            eventos.append({'fecha': fecha(x['data_entrada']),
                            'tramite': 'Certificado energético de edificio terminado' if nuevo else 'Certificado energético tras reforma del edificio',
                            'organo': FUENTE_CEE, 'url': ENLACE_CEE})
        slug, municipio, provincia = munis.resolver(muni_txt, prov)
        direccion = calle(via)
        if po:
            n = len(po['filas'])
            tipo, clase, instr = 'Primera ocupación', 'cedula', 'Cédula de habitabilidad'
            hito, hito_f = f'Primera ocupación de {n} viviendas', po['inicio']
            viviendas = n
            fuente = FUENTE_CED + (' y certificados energéticos' if cee else '')
            enlace = ENLACE_CED
            cuando = (f'el {fmt(po["inicio"])}' if po['fin'] == po['inicio'] else f'entre el {fmt(po["inicio"])} y el {fmt(po["fin"])}')
            texto = (f'{n} viviendas de esta parcela pidieron su primera cédula de habitabilidad {cuando}, '
                     f'sin cédulas en la parcela en los dos años anteriores: '
                     f'un edificio nuevo o rehabilitado que entra en uso.')
        else:
            reforma = not cee_nuevo
            hito_f = min(fecha(x['data_entrada']) for x in cee)
            anyos = [int(x['any_construccio']) for x in cee_nuevo if (x.get('any_construccio') or '').isdigit()]
            rehab = bool(anyos) and max(anyos) < hito_f.year - 3   # «nova construcció o gran rehabilitació» de un edificio antiguo
            tipo = 'Reforma de edificio' if reforma else 'Rehabilitación integral' if rehab else 'Obra nueva terminada'
            clase, instr = 'certificado', 'Certificado energético'
            hito = {'Reforma de edificio': 'Reforma de edificio terminada', 'Rehabilitación integral': 'Gran rehabilitación terminada',
                    'Obra nueva terminada': 'Edificio nuevo terminado'}[tipo]
            ncas = len({x['num_cas'] for x in cee})
            individuales = all('individual' in x['us_edifici'].lower() or 'unifamiliar' in x['us_edifici'].lower() for x in cee)
            viviendas = ncas if individuales and 'Residencial' in _usos(cee) else None
            fuente, enlace = FUENTE_CEE, ENLACE_CEE
            usos_txt = ', '.join(sorted({x['us_edifici'] for x in cee}))
            anyo = next((x['any_construccio'] for x in cee if x.get('any_construccio')), None)
            texto = (f'Certificado energético de {"edificio reformado" if reforma else "edificio rehabilitado" if rehab else "edificio nuevo terminado"} '
                     f'registrado el {fmt(hito_f)}' + (f'; {ncas} certificados en la parcela' if ncas > 1 else '') +
                     f'. Uso: {usos_txt}.' + (f' Año de construcción declarado: {anyo}.' if anyo else ''))
        if cee and po:
            texto += f' También tiene {len(cee)} certificado(s) energético(s) de edificio terminado o reformado.'
        usos = _usos(cee) if cee else ['Residencial']
        filas.append(fila(
            id='cat-' + p, tipo=tipo, titulo=f'{tipo} · {direccion}'[:180],
            resumen=f'{texto} Ubicación: {direccion}, {municipio}. Referencia catastral de la parcela: {p}. Fuente: {fuente}.',
            municipio=municipio, municipio_slug=slug, provincia=provincia, lat=lat, lng=lng, usos=usos,
            viviendas=viviendas, hito=hito, hito_fecha=hito_f, fecha_solicitud=hito_f,
            fecha_concesion=max(e['fecha'] for e in eventos), direccion=direccion, expediente=p,
            tipo_expediente=instr, enlace=enlace, fuente_nombre=fuente, etapa='Edificación', instrumento=instr,
            clase=clase, superficie_m2=round(sup) if sup else None, eventos=eventos))
    return filas


def calcular(fuente, munis, desde, inicial=False, hoy=None):
    """desde: primera fecha de inicio de las operaciones a publicar.
    En modo diario solo se recalculan las parcelas con actividad reciente."""
    hoy = hoy or date.today()
    if inicial:
        ced_rec = fuente.cedulas_desde(desde)
        cee = fuente.cee_desde(desde)
    else:
        ced_rec = fuente.cedulas_desde(hoy - timedelta(days=210))
        cee = fuente.cee_desde(hoy - timedelta(days=400))
    viv = collections.defaultdict(set)
    for x in ced_rec:
        if len(x['referencia_cadastral']) == 20:
            viv[x['referencia_cadastral'][:14]].add(x['referencia_cadastral'])
    cand = {p for p, v in viv.items() if len(v) >= MIN_VIVIENDAS}
    cee_parcelas = {x['referencia_cadastral'][:14] for x in cee if len(x['referencia_cadastral']) >= 14}
    print(f'  cédulas recientes {len(ced_rec)}, parcelas candidatas {len(cand)}, certificados {len(cee)} en {len(cee_parcelas)} parcelas', flush=True)
    ced = fuente.cedulas_de(cand | cee_parcelas)
    # Historial completo de certificados de cada parcela (no solo la ventana reciente).
    cee_todos = fuente.cee_de(cand | cee_parcelas)
    cee_por = collections.defaultdict(list)
    vistos = set()
    for x in cee_todos:
        if len(x['referencia_cadastral']) >= 14 and x['num_cas'] not in vistos:
            vistos.add(x['num_cas'])
            cee_por[x['referencia_cadastral'][:14]].append(x)
    return construir(ced, cee_por, munis, desde)
