"""Comunitat Valenciana.

  * Ayuntamiento de València, registros municipales de urbanismo (ArcGIS REST,
    geoportal.valencia.es): Programas de Actuación Integrada (capa 296),
    Programas de Actuación Aislada (295) y Agrupaciones de Interés Urbanístico
    (297). Pocos expedientes, mucho valor: agente urbanizador, reparcelación,
    inicio y recepción de las obras de urbanización.
  * Generalitat Valenciana (IVACE), certificados energéticos de edificios
    (dadesobertes.gva.es, CSV semestral por provincia): edificios NUEVOS y
    REFORMAS registrados. No trae fecha de registro: se toma la de fin de
    validez menos 10 años (la vigencia del certificado). Se quedan fuera las
    viviendas unifamiliares sueltas.
"""
import collections, csv, io, json, re
from datetime import date

from .comun import empresa, fecha, fecha_ms, fila, fmt, http, plano

GEO = 'https://geoportal.valencia.es/server/rest/services/OPENDATA/UrbanismoEInfraestructuras/MapServer'
WEB_REGISTRO = 'https://www.valencia.es/cas/urbanismo/registro-de-programas-y-aiu'
FUENTE_REG = 'registro de programas y AIU del Ayuntamiento de València'
FUENTE_CEE = 'certificados energéticos de la Generalitat Valenciana (IVACE)'
CEE_CSV = {
    'Valencia': 'https://dadesobertes.gva.es/dataset/a8a4b590-772d-4cba-a15c-fe6eff346431/resource/4e454fb5-1ba1-4ccd-8191-cc9b3700e47b/download/certificacion-energetica-de-edificios-en-valencia.csv',
}
CEE_DATASET = 'https://dadesobertes.gva.es/api/3/action/package_show?id=a8a4b590-772d-4cba-a15c-fe6eff346431'


def _capa(n):
    d = json.loads(http(f'{GEO}/{n}/query', {'where': '1=1', 'outFields': '*', 'returnGeometry': 'true', 'outSR': '4326', 'f': 'json'}))
    return d.get('features', [])


def _centro(geom):
    pts = [p for anillo in (geom or {}).get('rings', []) for p in anillo]
    if not pts:
        return None, None
    return sum(p[1] for p in pts) / len(pts), sum(p[0] for p in pts) / len(pts)


def _euros(v):
    if v in (None, ''):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r'[^\d,.]', '', str(v)).replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None


HITOS = [  # del más avanzado al menos
    ('f_act_recp', 'Urbanización', 'Recepción de las obras de urbanización'),
    ('f_ap_liq_d', 'Urbanización', 'Liquidación definitiva aprobada'),
    ('f_act_repl', 'Urbanización', 'Inicio de las obras de urbanización (acta de replanteo)'),
    ('c_licencia', 'Edificación', 'Licencia de edificación concedida'),
    ('s_licencia', 'Gestión', 'Licencia de edificación solicitada'),
    ('f_ins_rep', 'Gestión', 'Reparcelación inscrita en el Registro de la Propiedad'),
    ('f_apro_rep', 'Gestión', 'Reparcelación aprobada'),
    ('f_publi_co', 'Gestión', 'Convenio urbanístico publicado'),
    ('f_sus_conv', 'Gestión', 'Convenio urbanístico firmado'),
    ('f_acu_apro', 'Gestión', 'Programa aprobado'),
    ('f_inscrip', 'Gestión', 'Agrupación inscrita en el registro'),
    ('f_consti', 'Gestión', 'Agrupación constituida'),
]


def registros(munis):
    slug, municipio, provincia = munis.resolver('Valencia', 'Valencia')
    out = []
    for capa, clave, tipo in ((296, 'pai', 'Programa de actuación integrada'), (295, 'paa', 'Programa de actuación aislada'),
                              (297, 'aiu', 'Agrupación de interés urbanístico')):
        for f in _capa(capa):
            a = {k: v for k, v in f['attributes'].items() if v not in (None, '', ' ')}
            nombre = (a.get('pai') or a.get('paa') or a.get('aiu') or '').strip()
            if not nombre:
                continue
            num = a.get('n_registro') or a.get('n_reg_paa') or a.get('n_reg_aiu') or a.get('objectid')
            eventos = []
            for campo, etapa, texto in HITOS:
                d = fecha_ms(a.get(campo))
                if d and d <= date.today():
                    eventos.append({'fecha': d, 'tramite': texto, 'organo': FUENTE_REG, 'url': a.get('ficha') or WEB_REGISTRO, 'etapa': etapa})
            etapa = 'Gestión'
            hito, hito_f = (eventos[0]['tramite'], eventos[0]['fecha']) if eventos else (f'{tipo} inscrito en el registro municipal', None)
            for campo, et, texto in HITOS:   # etapa: la del hito más avanzado con fecha
                if any(e['tramite'] == texto for e in eventos):
                    etapa = et
                    hito = texto
                    hito_f = next(e['fecha'] for e in eventos if e['tramite'] == texto)
                    break
            if a.get('e_tramit') and plano(a['e_tramit']).startswith('finaliz') and etapa != 'Urbanización':
                etapa = 'Urbanización'
            agente = re.sub(r'\s+', ' ', re.sub(r'[“”"«»]', '', a.get('ag_urbaniz') or a.get('adjudicat') or '')).strip() or None
            promotor = empresa(agente) or (nombre if clave == 'aiu' else None)
            if clave == 'aiu':
                promotor = nombre if nombre.upper().startswith('AIU') else f'AIU {nombre}'
            objeto = ' '.join(a.get(f'objeto{i}', '') for i in range(1, 7)).strip()
            cargas = _euros(a.get('cargas_t'))
            lat, lng = _centro(f.get('geometry'))
            area = a.get('st_area(shape)')
            partes = [f'{tipo} «{nombre}» del registro municipal de urbanismo de València (n.º {num}).']
            if a.get('reg_gest'):
                partes.append(f'Gestión: {a["reg_gest"].lower()}.')
            if promotor:
                partes.append(f'{"Agente urbanizador" if clave != "aiu" else "Agrupación"}: {promotor.rstrip(".")}.')
            if a.get('situacion'):
                partes.append(f'Situación: {a["situacion"].lower()}.')
            if cargas:
                partes.append(f'Cargas de urbanización: {cargas:,.0f} €.'.replace(',', '.'))
            if area:
                partes.append(f'Superficie del ámbito: {area:,.0f} m².'.replace(',', '.'))
            if a.get('observa'):
                partes.append(f'Observaciones: {a["observa"].strip().rstrip(".")}.')
            if eventos:
                partes.append(f'Último hito: {hito.lower()} ({fmt(hito_f)}).')
            out.append(fila(
                id=f'vlc-{clave}-{num}', tipo=tipo, titulo=f'{tipo} · {nombre.title() if nombre.isupper() else nombre}'[:180],
                resumen=' '.join(partes) + f' Fuente: {FUENTE_REG}.',
                municipio=municipio, municipio_slug=slug, provincia=provincia, lat=lat, lng=lng, usos=[],
                promotor=promotor, promotor_rol='Agente urbanizador' if clave != 'aiu' and promotor else ('Agrupación de propietarios' if promotor else None),
                hito=hito, hito_fecha=hito_f, fecha_solicitud=fecha_ms(a.get('f_acu_apro') or a.get('f_consti')),
                fecha_concesion=hito_f, direccion=a.get('paa') if clave == 'paa' else None,
                distrito=(a.get('ambito') or '').title() or None,
                expediente=f'{a.get("u_gestora", "")}/{a.get("anyo") or a.get("anyo_e") or ""}/{a.get("n_exp", "")}'.strip('/'),
                procedimiento=a.get('reg_gest'), tipo_expediente=tipo, descripcion=(objeto or None),
                enlace=a.get('ficha') or WEB_REGISTRO, fuente_nombre=FUENTE_REG, etapa=etapa,
                instrumento='Gestión urbanística', clase='registro', superficie_m2=round(area) if area else None,
                eventos=[{k: v for k, v in e.items() if k != 'etapa'} for e in eventos]))
    return out


# ------------------------------------------------------------------ certificados energéticos
def _cee_urls():
    """CSV de cada provincia del conjunto de datos (Valencia, Alicante, Castellón)."""
    try:
        d = json.loads(http(CEE_DATASET))
        urls = {}
        for r in d['result']['resources']:
            u = r.get('url', '')
            if u.endswith('.csv'):
                m = re.search(r'edificios-en-(\w+)\.csv', u)
                urls[(m.group(1) if m else u).title()] = u
        return urls or CEE_CSV
    except Exception:
        return CEE_CSV


USOS_SUELTOS = ('VIVIENDA/S UNIFAMILIAR', 'VIVIENDA INDIVIDUAL', 'LOCAL COMERCIAL')


def certificados(munis, desde, ficheros=None):
    urls = ficheros or _cee_urls()
    out = []
    for prov, u in urls.items():
        datos = open(u, 'rb').read() if not u.startswith('http') else http(u, timeout=600)
        filas = list(csv.DictReader(io.StringIO(datos.decode('utf-8', errors='replace')), delimiter=';'))
        g = collections.defaultdict(list)
        for x in filas:
            if x['TIPO_REGISTRO'] not in ('NUEVO', 'REFORMA'):
                continue
            hasta = fecha(x['VALIDO_HASTA'])
            if not hasta:
                continue
            m = re.match(r'^[A-Z](\d{4})', x['REGISTRO'] or '')
            anyo_reg = int(m.group(1)) if m else None
            estimada = date(hasta.year - 10, hasta.month, min(hasta.day, 28))
            if anyo_reg and estimada.year != anyo_reg:   # renovado o vigencia distinta: mitad del año de registro
                estimada = date(anyo_reg, 7, 1)
            x['_fecha'] = estimada
            if x['_fecha'] < desde or x['_fecha'] > date.today():
                continue
            anyo_obra = int(x['ANYO_CONSTRUCCION']) if (x['ANYO_CONSTRUCCION'] or '').isdigit() else None
            if x['TIPO_REGISTRO'] == 'NUEVO' and anyo_obra and anyo_obra < x['_fecha'].year - 3:
                continue   # «nuevo» de un edificio antiguo: legalización, no obra nueva
            rc = (x['REFERENCIA_CATASTRAL'] or '').strip()
            clave = rc[:14] if len(rc) >= 14 else 'dir-' + plano(x['DIRECCION'])[:60]
            g[(x['TIPO_REGISTRO'], clave)].append(x)
        for (tipo_reg, clave), xs in g.items():
            usos_txt = sorted({x['USO_EDIFICIO'] for x in xs})
            if len(xs) < 2 and all(u in USOS_SUELTOS + ('OTROS',) for u in usos_txt):
                continue
            x0 = xs[0]
            nuevo = tipo_reg == 'NUEVO'
            tipo = 'Edificio terminado' if nuevo else 'Reforma de edificio'
            hito_f = min(x['_fecha'] for x in xs)
            direccion = re.sub(r'(\s*-)+\s*,', ',', x0['DIRECCION']).split(',')[0].strip().title()
            slug, municipio, provincia = munis.resolver(x0['MUNICIPIO'].title(), x0['PROVINCIA'].title())
            u = ' '.join(usos_txt)
            usos = []
            if 'VIVIENDA' in u:
                usos.append('Residencial')
            if 'HOTEL' in u:
                usos.append('Hotelero')
            if re.search(r'OFICINA|COMERCIAL|RESTAURANTE', u):
                usos.append('Terciario')
            if re.search(r'ENSEÑANZA|HOSPITAL|SANITARI|DEPORTIV', u):
                usos.append('Dotacional')
            individuales = all(v in ('VIVIENDA/S UNIFAMILIAR', 'VIVIENDA INDIVIDUAL') for v in usos_txt)
            viviendas = len(xs) if individuales else None
            anyo = next((x['ANYO_CONSTRUCCION'] for x in xs if x['ANYO_CONSTRUCCION']), None)
            eventos = [{'fecha': x['_fecha'], 'tramite': f'Certificado energético registrado ({"edificio nuevo" if nuevo else "reforma"})',
                        'organo': FUENTE_CEE, 'url': 'https://dadesobertes.gva.es/es/dataset/a8a4b590-772d-4cba-a15c-fe6eff346431'} for x in xs[:20]]
            texto = (f'{len(xs)} certificado(s) energético(s) de {"edificio nuevo" if nuevo else "edificio reformado"} registrado(s) '
                     f'hacia {fmt(hito_f)} (fecha estimada: fin de validez menos 10 años). Uso: {", ".join(usos_txt).lower()}.'
                     + (f' Año de construcción: {anyo}.' if anyo else ''))
            out.append(fila(
                id=f'cv-{"n" if nuevo else "r"}-{slug[:30]}-{clave}', tipo=tipo, titulo=f'{tipo} · {direccion}'[:180],
                resumen=f'{texto} Ubicación: {direccion}, {municipio}. Fuente: {FUENTE_CEE}.',
                municipio=municipio, municipio_slug=slug, provincia=provincia, usos=usos, viviendas=viviendas,
                hito='Edificio nuevo terminado' if nuevo else 'Reforma de edificio terminada', hito_fecha=hito_f,
                fecha_solicitud=hito_f, direccion=direccion, expediente=x0['REGISTRO'],
                tipo_expediente='Certificado energético', enlace='https://dadesobertes.gva.es/es/dataset/a8a4b590-772d-4cba-a15c-fe6eff346431',
                fuente_nombre=FUENTE_CEE, etapa='Edificación', instrumento='Certificado energético', clase='certificado',
                eventos=eventos))
    return out
