"""Cataluña: obra nueva terminada y primera ocupación, por parcela catastral.

Fuentes (Generalitat de Catalunya, datos abiertos, Socrata):
  * Cèdules d'habitabilitat (3pqu-s3ga): una cédula por vivienda. El dataset
    NO dice si es de primera o de segunda ocupación (renovación, compraventa,
    alquiler). Un edificio nuevo o rehabilitado aparece como varias viviendas
    que piden su primera cédula en UNA solicitud conjunta: comparten expediente
    en numero_cedula (CHB0285542 24 001…028 = provincia, número, año y orden).
    Las segundas ocupaciones de pisos sueltos van cada una con su expediente
    (sufijo 001) y suelen coincidir con un certificado energético de
    compraventa o alquiler del mismo piso. Se exige la solicitud conjunta (o un
    certificado de edificio terminado) y se descartan las parcelas con indicios
    de edificio existente (ver `indicios_existente`).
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

MIN_VIVIENDAS = 4          # primeras cédulas en la ventana (y en la solicitud conjunta)
VENTANA = timedelta(days=180)
SIN_ACTIVIDAD = timedelta(days=730)
PROPORCION = 0.7
RAFAGA = timedelta(days=30)            # solicitudes aún sin número: casi todas en un mes
BLOQUE_VIVIENDAS = 10                  # bloque que entra en uso de golpe con solicitudes separadas
BLOQUE_DIAS = timedelta(days=7)
HISTORIAL_EXISTENTE = timedelta(days=5 * 365)
ANTIGUEDAD = 10                        # años: «año de construcción» anterior = edificio existente
ESTADOS_FALLIDOS = {'Denegada', 'Arxivada', 'Fora de termini', 'Revocada'}
MOTIVOS_EXISTENTE = ('compra', 'lloguer', 'alquiler', 'volunt', 'renova', 'ajut', 'ayuda', 'administraci', 'avaluaci', 'evaluaci')
SEL_CED = 'numero_cedula,estat_cedula,referencia_cadastral,tipusvia,nomvia,numinici,municipi,provincia,superficie_util,data_solicitud,data_resolucio,latitud,longitud'
SEL_CEE = ('num_cas,adre_a,numero,poblacio,nom_provincia,referencia_cadastral,metres_cadastre,any_construccio,us_edifici,'
           'motiu_de_la_certificacio,tipus_tramit,tipus_terciari,normativa_construcci,rehabilitacio_energetica,latitud,longitud,data_entrada')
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
        """Todos los certificados de las parcelas (también compraventas y alquileres:
        son indicios de edificio existente). construir() filtra los que definen la operación."""
        out = []
        for w in _prefijos(parcelas):
            out += socrata_csv(CEE, SEL_CEE, w)
        return out


class Local:
    """Ficheros descargados (carga inicial): cédulas recientes con todas sus
    columnas, historial de cédulas (referencia y fecha) y certificados."""

    def __init__(self, recientes, historial, cee):
        self.rec = list(csv.DictReader(open(recientes)))
        self.hist = historial
        self.cee = list(csv.DictReader(open(cee)))
        # Ficheros de una descarga anterior a las columnas nuevas: sin numero_cedula ninguna
        # solicitud sería conjunta y sin normativa_construcci faltarían indicios. Mejor parar.
        faltan = [c for c in ('numero_cedula', 'estat_cedula') if self.rec and c not in self.rec[0]]
        faltan += [c for c in ('normativa_construcci', 'any_construccio') if self.cee and c not in self.cee[0]]
        if faltan:
            raise SystemExit(f'Ficheros locales sin {", ".join(faltan)}: vuelve a descargarlos con radar_fuentes.descargar_cataluna')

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
        return [x for x in self.cee if x['referencia_cadastral'][:14] in ps]


def _cee_valido(x):
    m = (x.get('motiu_de_la_certificacio') or '').lower()
    nuevo = x.get('tipus_tramit') == 'Edificis acabats' and 'onstrucci' in m
    reforma = ('reformes' in m or 'reformas' in m) and (x.get('us_edifici') or '').startswith(('Bloc', 'Bloque'))
    return nuevo or reforma


def _anyo(x):
    a = (x.get('any_construccio') or '').strip()
    return int(a) if a.isdigit() and 1500 < int(a) < 2100 else None


def _motivo_rehab(x):
    """El motivo admite gran rehabilitación («Nova construcció o gran rehabilitació»).
    «Nova construcció» a secas (formulario de 2016-2022 y de 2026) es obra nueva."""
    return 'rehabilit' in (x.get('motiu_de_la_certificacio') or '').lower()


def _ampliacion(x):
    return 'ampli' in (x.get('motiu_de_la_certificacio') or '').lower() and x.get('tipus_tramit') == 'Edificis acabats'


# ------------------------------------------------------------------ señales
def expediente(numero_cedula):
    """«CHB02855424008» → «CHB02855424»: las cédulas de una misma solicitud
    comparten todo menos los tres últimos dígitos (orden dentro del expediente)."""
    n = (numero_cedula or '').strip()
    return n[:-3] if len(n) > 6 and n[-3:].isdigit() else None


def primera_ocupacion(cedulas):
    """Ventana más reciente de primeras cédulas de una parcela, o None.
    Además de la ventana devuelve `conjunta`: cuántas de sus cédulas comparten
    la solicitud (expediente) más grande."""
    cedulas = [x for x in cedulas if x.get('estat_cedula') not in ESTADOS_FALLIDOS]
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
    # El dataset repite viviendas: una fila «En tramitació» que no se cierra y otra
    # posterior «Atorgada» con su número. El expediente y la resolución se buscan en
    # todas las filas de esas viviendas desde el inicio de la ventana.
    rcs = {x['referencia_cadastral'] for x in sel}
    suyas = [x for x in cedulas if x['referencia_cadastral'] in rcs and (d := fecha(x['data_solicitud'])) and d >= ini]
    por_exp = collections.defaultdict(set)
    for x in suyas:
        if e := expediente(x.get('numero_cedula')):
            por_exp[e].add(x['referencia_cadastral'])
    exp, conjunta = max(((e, len(v)) for e, v in por_exp.items()), key=lambda t: t[1], default=(None, 0))
    sin_numero = len(rcs - {rc for v in por_exp.values() for rc in v})
    rafaga = sum(1 for x in sel if fecha(x['data_solicitud']) <= ini + RAFAGA)
    rafaga_semana = sum(1 for x in sel if fecha(x['data_solicitud']) <= ini + BLOQUE_DIAS)
    otorgada = {}
    for x in suyas:
        if x.get('estat_cedula') in (None, '', 'Atorgada', 'Caducada') and (d := fecha(x.get('data_resolucio'))):
            otorgada[x['referencia_cadastral']] = min(d, otorgada.get(x['referencia_cadastral'], d))
    resol = list(otorgada.values())
    return {'inicio': ini, 'fin': max(fecha(x['data_solicitud']) for x in sel), 'filas': sel,
            'previas': [d for d in todas if d < ini], 'expediente': exp, 'conjunta': conjunta,
            'sin_numero': sin_numero, 'rafaga': rafaga / len(sel), 'rafaga_semana': rafaga_semana,
            'otorgadas': len(resol), 'concesion': max(resol) if resol else None}


def indicios_existente(po, cee_parcela):
    """Motivos para pensar que las cédulas son de un edificio que ya existía
    (renovaciones o segundas ocupaciones), con el año de construcción si consta."""
    ini = po['inicio']
    motivos = []
    if po['previas'] and min(po['previas']) < ini - HISTORIAL_EXISTENTE:
        motivos.append(f'la parcela tiene cédulas desde {min(po["previas"]).year}')
    existentes = [x for x in cee_parcela if (x.get('tipus_tramit') or '').startswith('Edificis existents')
                  and any(k in (x.get('motiu_de_la_certificacio') or '').lower() for k in MOTIVOS_EXISTENTE)
                  and (d := fecha(x.get('data_entrada'))) and ini - timedelta(days=120) <= d <= ini + VENTANA * 3]
    if existentes:
        motivos.append(f'{len(existentes)} certificado(s) energético(s) de compraventa o alquiler de pisos de la parcela en esas fechas')
    # El año de un certificado de edificio terminado no prueba nada: en obra nueva suele
    # ser el que el Catastro aún da a la parcela. Solo cuentan los de edificios existentes.
    anyos = [a for x in cee_parcela if x.get('tipus_tramit') != 'Edificis acabats' and (a := _anyo(x))]
    if anyos and max(anyos) < ini.year - ANTIGUEDAD:
        motivos.append(f'año de construcción declarado {max(anyos)}')
    elif any((x.get('normativa_construcci') or '') in ('Abans de 1979', 'Antes de 1979', 'NBE-CT-79', 'NRE-AT-87') for x in cee_parcela) \
            and not any(x.get('tipus_tramit') == 'Edificis acabats' for x in cee_parcela):
        motivos.append('edificio anterior al CTE según sus certificados energéticos')
    return motivos, (max(anyos) if anyos else None)


def decidir_cedulas(po, cee_parcela):
    """¿Las primeras cédulas son una operación (edificio nuevo o rehabilitado que
    entra en uso)? Devuelve None (descartar) o un dict con la lectura."""
    if not po:
        return None
    ini = po['inicio']
    terminado = [x for x in cee_parcela if x.get('tipus_tramit') == 'Edificis acabats' and _cee_valido(x)
                 and (d := fecha(x.get('data_entrada'))) and d >= ini - SIN_ACTIVIDAD]
    motivos, anyo = indicios_existente(po, cee_parcela)
    # Un certificado de nueva construcción explícita («Nova construcció», sin «gran
    # rehabilitació») gana al historial de la parcela: derribo y obra nueva.
    obra_nueva = [x for x in terminado if not _motivo_rehab(x)]
    anteriores = motivos if obra_nueva else []
    if obra_nueva:
        motivos = []
    conjunta = po['conjunta'] >= MIN_VIVIENDAS
    # Solicitudes aún sin número (en tramitación): se aceptan solo si llegan juntas y nada dice que el edificio ya existía.
    pendiente = po['sin_numero'] >= MIN_VIVIENDAS and po['rafaga'] >= 0.8 and not motivos
    # Bloque terminado hace tiempo (o que cambia de manos) que entra en uso de golpe: muchas
    # viviendas en una semana, cada una con su solicitud, sin indicios de edificio antiguo.
    bloque = po['rafaga_semana'] >= BLOQUE_VIVIENDAS and po['rafaga_semana'] >= 0.8 * len(po['filas']) and not motivos
    if not (conjunta or pendiente or bloque or (terminado and po['rafaga'] >= 0.8)):
        return None
    if motivos and not conjunta:
        return None
    if bloque and not conjunta and not terminado:
        return {'terminado': [], 'motivos': [], 'anyo': anyo, 'lectura': 'entrada en uso'}
    nuevo = bool(obra_nueva) or (bool(terminado) and not motivos and not any(_motivo_rehab(x) and (_anyo(x) or 9999) < ini.year - 3 for x in terminado))
    return {'terminado': terminado, 'motivos': motivos, 'anyo': anyo, 'anteriores': anteriores,
            'lectura': 'nuevo' if nuevo else 'rehabilitado' if motivos else 'nuevo o rehabilitado'}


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


def tipo_certificado(cee_nuevo, cee_parcela, ced_parcela, hito_f):
    """Tipo de la operación de un certificado de edificio terminado.
    Solo se habla de rehabilitación si el motivo la admite, el año declarado es
    antiguo y hay rastro de que el edificio ya existía (certificados o cédulas
    de años anteriores); el año declarado por sí solo no basta (en obra nueva
    suele ser el que aún figura en el Catastro para la parcela)."""
    if cee_nuevo and all(_ampliacion(x) for x in cee_nuevo):
        return 'Obra nueva terminada', 'Ampliación terminada', 'ampliación de edificio con entidad independiente terminada'
    anyos = [a for x in cee_nuevo if (a := _anyo(x))]
    antiguo = bool(anyos) and max(anyos) < hito_f.year - 3
    admite = any(_motivo_rehab(x) for x in cee_nuevo)
    if not (antiguo and admite):
        return 'Obra nueva terminada', 'Edificio nuevo terminado', 'edificio nuevo terminado'
    limite = hito_f - timedelta(days=365)
    existia = any((x.get('tipus_tramit') or '').startswith('Edificis existents') and (d := fecha(x.get('data_entrada'))) and d < limite
                  for x in cee_parcela) or any((d := fecha(x.get('data_solicitud'))) and d < limite for x in ced_parcela)
    if existia or any(x.get('rehabilitacio_energetica') == 'SI' for x in cee_nuevo):
        return 'Rehabilitación integral', 'Gran rehabilitación terminada', 'edificio rehabilitado'
    return 'Obra nueva terminada', 'Edificio terminado (nueva construcción o gran rehabilitación)', 'edificio terminado por nueva construcción o gran rehabilitación'


def construir(ced_por_parcela, cee_por_parcela, munis, desde):
    """cee_por_parcela: todos los certificados de cada parcela (los de compraventa
    o alquiler solo sirven de indicio; la operación la definen los de _cee_valido)."""
    filas = []
    for p in sorted(set(ced_por_parcela) | set(cee_por_parcela)):
        cee_parcela = [x for x in cee_por_parcela.get(p, []) if fecha(x.get('data_entrada'))]
        ced_parcela = ced_por_parcela.get(p, [])
        po = primera_ocupacion(ced_parcela)
        if po and po['inicio'] < desde:
            po = None
        lectura = decidir_cedulas(po, cee_parcela)
        if not lectura:
            po = None
        cee_hist = [x for x in cee_parcela if _cee_valido(x)]
        cee = [x for x in cee_hist if fecha(x['data_entrada']) >= desde]          # los que definen la operación
        antiguos = [x for x in cee_hist if fecha(x['data_entrada']) < desde]      # antecedentes, solo en la cronología
        cee_nuevo = [x for x in cee if x['tipus_tramit'] == 'Edificis acabats']
        if not po and not (cee and _cee_cuenta(cee)):
            continue
        eventos = []
        fecha_concesion = None
        if po:
            ref = po['filas']
            n = len(ref)
            via = ' '.join(t for t in (ref[0].get('tipusvia'), ref[0].get('nomvia'), ref[0].get('numinici')) if t).strip()
            muni_txt, prov = ref[0]['municipi'], ref[0]['provincia']
            lat, lng = _centro(ref)
            sup = sum(_num(x.get('superficie_util')) or 0 for x in ref) or None
            eventos.append({'fecha': po['inicio'], 'tramite': 'Primeras cédulas de habitabilidad solicitadas', 'organo': FUENTE_CED, 'url': ENLACE_CED})
            if po['fin'] > po['inicio']:
                eventos.append({'fecha': po['fin'], 'tramite': f'Última solicitud de primera cédula ({n} viviendas)', 'organo': FUENTE_CED, 'url': ENLACE_CED})
            if po['concesion']:
                fecha_concesion = po['concesion']
                eventos.append({'fecha': po['concesion'], 'tramite': f'Cédulas de habitabilidad otorgadas: {po["otorgadas"]} de {n} viviendas',
                                'organo': FUENTE_CED, 'url': ENLACE_CED})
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
            juntas = (f' en una misma solicitud (expediente {po["expediente"]})' if po['conjunta'] >= MIN_VIVIENDAS else '')
            texto = f'{n} viviendas de esta parcela pidieron su primera cédula de habitabilidad{juntas} {cuando}'
            texto += (f'; otorgadas el {fmt(po["concesion"])}.' if po['concesion'] and po['otorgadas'] == n else
                      f'; {po["otorgadas"]} otorgadas, la última el {fmt(po["concesion"])}.' if po['concesion'] else '; en tramitación.')
            if lectura['lectura'] == 'nuevo':
                texto += ' La parcela tiene certificado energético de edificio nuevo terminado: edificio nuevo que entra en uso.'
                if lectura.get('anteriores'):
                    texto += f' Hubo un edificio anterior en la parcela ({"; ".join(lectura["anteriores"])}): derribo y obra nueva.'
            elif lectura['lectura'] == 'rehabilitado':
                texto += (f' Edificio existente ({"; ".join(lectura["motivos"])}): viviendas que salen de una rehabilitación, '
                          f'división o cambio de uso del edificio.')
            elif lectura['lectura'] == 'entrada en uso':
                texto += (' Cada vivienda con su propia solicitud y sin certificado energético de obra terminada: '
                          'bloque que entra en uso de golpe (terminado antes o que cambia de titular), sin obra reciente acreditada.')
            else:
                texto += ' Edificio nuevo o rehabilitado que entra en uso.'
        else:
            reforma = not cee_nuevo
            hito_f = min(fecha(x['data_entrada']) for x in cee)
            if reforma:
                tipo, hito, que = 'Reforma de edificio', 'Reforma de edificio terminada', 'edificio reformado'
            else:
                tipo, hito, que = tipo_certificado(cee_nuevo, cee_parcela, ced_parcela, hito_f)
            clase, instr = 'certificado', 'Certificado energético'
            ncas = len({x['num_cas'] for x in cee})
            individuales = all('individual' in x['us_edifici'].lower() or 'unifamiliar' in x['us_edifici'].lower() for x in cee)
            viviendas = ncas if individuales and 'Residencial' in _usos(cee) else None
            fuente, enlace = FUENTE_CEE, ENLACE_CEE
            usos_txt = ', '.join(sorted({x['us_edifici'] for x in cee}))
            motivos_txt = ', '.join(sorted({x['motiu_de_la_certificacio'] for x in cee}))
            anyo = next((x['any_construccio'] for x in cee if x.get('any_construccio')), None)
            texto = (f'Certificado energético de {que} registrado el {fmt(hito_f)}' + (f'; {ncas} certificados en la parcela' if ncas > 1 else '') +
                     f'. Motivo: {motivos_txt}. Uso: {usos_txt}.' + (f' Año de construcción declarado: {anyo}.' if anyo else ''))
        if cee and po:
            texto += f' También tiene {len(cee)} certificado(s) energético(s) de edificio terminado o reformado.'
        if not po:
            fecha_concesion = max(e['fecha'] for e in eventos)
        usos = _usos(cee) if cee else ['Residencial']
        filas.append(fila(
            id='cat-' + p, tipo=tipo, titulo=f'{tipo} · {direccion}'[:180],
            resumen=f'{texto} Ubicación: {direccion}, {municipio}. Referencia catastral de la parcela: {p}. Fuente: {fuente}.',
            municipio=municipio, municipio_slug=slug, provincia=provincia, lat=lat, lng=lng, usos=usos,
            viviendas=viviendas, hito=hito, hito_fecha=hito_f, fecha_solicitud=hito_f,
            fecha_concesion=fecha_concesion, direccion=direccion, expediente=p,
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
