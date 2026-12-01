"""Utilidades comunes de las fuentes externas del radar.

Las filas van a homes.radar_licencia con licencia_id NULL (ver la migración
20261202010000_radar_fuentes_externas.sql). Cada fila lleva una `huella` (hash
de su contenido): el cargador solo escribe las que cambian.
"""
import csv, hashlib, io, json, os, re, time, unicodedata, urllib.parse, urllib.request
from datetime import date

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
UA = 'homes-radar/1.0 (datos abiertos)'


def db_url():
    url = os.environ.get('SUPABASE_DB_URL')
    if url:
        return url
    ruta = os.path.join(RAIZ, '.env')
    if os.path.exists(ruta):
        for linea in open(ruta):
            if linea.startswith('SUPABASE_DB_URL='):
                return linea.split('=', 1)[1].strip().strip('"')
    raise SystemExit('Falta SUPABASE_DB_URL')


def http(url, params=None, intentos=4, timeout=180):
    if params:
        url += '?' + urllib.parse.urlencode(params)
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception:
            if i == intentos - 1:
                raise
            time.sleep(5 * (i + 1))


def socrata_csv(recurso, select, where, orden=None, pagina=50000):
    """Descarga paginada de un recurso Socrata en CSV (lista de dicts)."""
    filas, offset = [], 0
    while True:
        p = {'$select': select, '$where': where, '$limit': pagina, '$offset': offset}
        if orden:
            p['$order'] = orden
        texto = http(f'https://analisi.transparenciacatalunya.cat/resource/{recurso}.csv', p).decode('utf-8')
        lote = list(csv.DictReader(io.StringIO(texto)))
        filas += lote
        if len(lote) < pagina:
            return filas
        offset += pagina


def plano(t):
    t = unicodedata.normalize('NFKD', (t or '').lower())
    return ''.join(c for c in t if not unicodedata.combining(c))


def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', plano(t).replace('·', '')).strip('-')


def nombre_municipio(t):
    """«Prat de Llobregat, el» → «El Prat de Llobregat»; «Hospitalet de Llobregat, l'» → «L'Hospitalet de Llobregat»."""
    t = re.sub(r'^(.*?)\s*\(([^)]+)\)$', r'\1, \2', (t or '').strip()).strip()
    m = re.match(r"^(.*),\s*(el|la|els|les|l'|los|las|lo|o|a|as|os)$", t, re.I)
    if m:
        art = m.group(2)
        art = art[0].upper() + art[1:]
        t = f"{art}{'' if art.endswith(chr(39)) else ' '}{m.group(1)}"
    return t


def calle(t):
    """«Carrer CABANYA 18» → «Carrer Cabanya 18» (sin tocar «de», «del»…)."""
    pal = (t or '').split()
    return ' '.join(w.capitalize() if w.isupper() and len(w) > 2 else w for w in pal)


def fecha(v):
    if not v:
        return None
    v = str(v)
    if re.match(r'^\d{4}-\d{2}-\d{2}', v):
        return date.fromisoformat(v[:10])
    m = re.match(r'^(\d{1,2})/(\d{1,2})/(\d{4})', v)
    if m:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    return None


def fecha_ms(v):
    if v in (None, '', 0):
        return None
    return date.fromtimestamp(int(v) / 1000)


def fmt(d):
    return d.strftime('%d/%m/%Y') if d else None


EMPRESA = re.compile(r'(\b|,\s*)(s\.?\s?l\.?u?|s\.?\s?a\.?u?|sdad|ltda|s\.?\s?coop)\.?\s*$|\b(sociedad|cooperativa|fundaci[oó]n|empresa municipal|ayuntamiento|aiu|agrupaci[oó]n de inter[eé]s)\b', re.I)


def empresa(nombre):
    """Solo entidades: nunca nombres de personas."""
    n = (nombre or '').strip()
    return n[:160] if n and EMPRESA.search(n) else None


class Municipios:
    """Slug y provincia del radar a partir del nombre (homes.municipio + radar_municipio_provincia)."""

    def __init__(self, cur):
        cur.execute("SELECT slug, nombre, provincia FROM homes.municipio")
        self.por_nombre = {}
        self.provincia = {}
        for s, n, p in cur.fetchall():
            self.por_nombre.setdefault(slug(n), (s, n))
            self.provincia[s] = p
        cur.execute("SELECT slug, provincia FROM homes.radar_municipio_provincia")
        for s, p in cur.fetchall():
            self.provincia[s] = p

    ALIAS = {'alacant': 'alicante', 'castello': 'castellon', 'castello-de-la-plana': 'castellon', 'gerona': 'girona', 'lerida': 'lleida'}

    def _misma_provincia(self, a, b):
        a, b = slug(a or ''), slug(b or '')
        a, b = self.ALIAS.get(a, a), self.ALIAS.get(b, b)
        return not a or not b or a in b or b in a

    def resolver(self, nombre, provincia):
        n = nombre_municipio(nombre)
        k = slug(n)
        if k in self.por_nombre:
            s, n2 = self.por_nombre[k]
            p = self.provincia.get(s)
            if self._misma_provincia(p, provincia):
                return s, n2, p or provincia
            k = f'{k}-{slug(provincia)}'   # homónimo de otra provincia (Mieres de Girona ≠ Mieres de Asturias)
        return k, n, provincia


CAMPOS = ['id', 'tipo', 'titulo', 'resumen', 'municipio', 'municipio_slug', 'provincia', 'lat', 'lng', 'usos',
          'viviendas', 'promotor', 'promotor_rol', 'hito', 'hito_fecha', 'fecha_solicitud', 'fecha_concesion',
          'direccion', 'distrito', 'expediente', 'procedimiento', 'tipo_expediente', 'descripcion', 'enlace',
          'fuente_nombre', 'buscar', 'completitud', 'etapa', 'instrumento', 'clase', 'superficie_m2', 'eventos']


def fila(**k):
    """Completa una fila de homes.radar_licencia y calcula buscar, completitud y huella."""
    f = {c: k.get(c) for c in CAMPOS}
    f['usos'] = f['usos'] or []
    f['buscar'] = plano(' '.join(str(x) for x in (f['tipo'], f['titulo'], f['direccion'], f['municipio'], f['promotor'],
                                                     f['tipo_expediente'], f['descripcion'], f['fuente_nombre']) if x))
    f['completitud'] = ((f['viviendas'] is not None) + (f['promotor'] is not None) + (f['hito_fecha'] is not None)
                        + 1 + (f['lat'] is not None))
    eventos = sorted(f['eventos'] or [], key=lambda e: e['fecha'], reverse=True)
    f['eventos'] = json.dumps(eventos, ensure_ascii=False, default=str) if eventos else None
    f['huella'] = hashlib.md5(json.dumps({c: f[c] for c in CAMPOS}, sort_keys=True, default=str).encode()).hexdigest()
    return f
