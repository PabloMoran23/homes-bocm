"""Genera lib/radar-hero-map.ts: España como retícula de puntos para la cabecera del radar,
a partir de data/province-boundaries.json (IGN). Canarias va en un recuadro abajo a la izquierda.

Cada fila se guarda como tramos [x inicial, nº de puntos] para que el fichero pese poco."""
import json, math, os

AQUI = os.path.dirname(os.path.abspath(__file__))
src = json.load(open(os.path.join(AQUI, '..', 'data', 'province-boundaries.json')))['provinces']
W, H = 640, 520
PASO = 9.5          # separación entre puntos (unidades del viewBox)
LAT0 = math.radians(40)
CANARIAS = {'las-palmas', 'santa-cruz-de-tenerife'}

# Ciudades donde «salta» una señal (lon, lat). Las cuatro primeras llevan nombre.
CIUDADES = [
    ('Madrid', -3.70, 40.42), ('Barcelona', 2.17, 41.39), ('Valencia', -0.38, 39.47), ('Sevilla', -5.98, 37.39),
    ('Málaga', -4.42, 36.72), ('Bilbao', -2.93, 43.26), ('Zaragoza', -0.88, 41.65), ('Alicante', -0.48, 38.35),
    ('Valladolid', -4.72, 41.65), ('A Coruña', -8.41, 43.36), ('Palma', 2.65, 39.57), ('Murcia', -1.13, 37.99),
    ('Granada', -3.60, 37.18), ('Oviedo', -5.85, 43.36), ('Pamplona', -1.64, 42.81), ('Córdoba', -4.78, 37.89),
    ('Santander', -3.80, 43.46), ('Badajoz', -6.97, 38.88), ('Las Palmas', -15.43, 28.12), ('Toledo', -4.02, 39.86),
]
ROTULOS = 4


def proj(lon, lat):
    return lon * math.cos(LAT0), -lat


rings = {}
for key, prov in src.items():
    if key.startswith('territorios'): continue
    g = prov['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    rings[key] = [[proj(lon, lat) for lon, lat in poly[0]] for poly in polys]


def bbox(keys):
    pts = [p for k in keys for ring in rings[k] for p in ring]
    return min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts)


pad = 14
main = [k for k in rings if k not in CANARIAS]
minx, miny, maxx, maxy = bbox(main)
s = min((W - 2 * pad) / (maxx - minx), (H - 2 * pad) / (maxy - miny))
ox_main = (W - (maxx - minx) * s) / 2
cminx, cminy, cmaxx, cmaxy = bbox(CANARIAS)
cs = s * 1.05
ch = (cmaxy - cminy) * cs
cox, coy = pad, H - pad - ch


def to_main(x, y): return (x - minx) * s + ox_main, (y - miny) * s + pad
def to_can(x, y): return (x - cminx) * cs + cox, (y - cminy) * cs + coy


placed = [[(to_can if k in CANARIAS else to_main)(x, y) for x, y in ring] for k in rings for ring in rings[k]]
boxes = [(min(x for x, _ in r), min(y for _, y in r), max(x for x, _ in r), max(y for _, y in r)) for r in placed]


def inside(px, py):
    for ring, (x1, y1, x2, y2) in zip(placed, boxes):
        if not (x1 <= px <= x2 and y1 <= py <= y2): continue
        c = False
        for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
            if (ay > py) != (by > py) and px < (bx - ax) * (py - ay) / (by - ay) + ax: c = not c
        if c: return True
    return False


filas = []
fy = PASO * math.sqrt(3) / 2   # retícula hexagonal: filas alternas desplazadas medio paso
y, i = PASO / 2, 0
while y < H:
    off = PASO / 2 if i % 2 else 0
    xs = [round(off + PASO / 2 + j * PASO, 1) for j in range(int(W / PASO) + 1)]
    xs = [x for x in xs if x < W]
    dentro = [inside(x, y) for x in xs]
    tramos, j = [], 0
    while j < len(xs):
        if dentro[j]:
            k = j
            while k + 1 < len(xs) and dentro[k + 1]: k += 1
            tramos += [xs[j], k - j + 1]; j = k + 1
        else: j += 1
    if tramos: filas.append([round(y, 1), *tramos])
    y += fy; i += 1

ciudades = []
for idx, (name, lon, lat) in enumerate(CIUDADES):
    x, y = proj(lon, lat)
    px, py = to_can(x, y) if lon < -12 else to_main(x, y)
    ciudades.append({'nombre': name, 'x': round(px, 1), 'y': round(py, 1), **({'rotulo': True} if idx < ROTULOS else {})})

total = sum(t for f in filas for t in f[2::2])
ts = ('// Generado por scripts/build-radar-hero-map.py a partir de los límites del IGN. No editar a mano.\n'
      f'export const HERO_MAP_W = {W};\nexport const HERO_MAP_H = {H};\nexport const HERO_MAP_PASO = {PASO};\n'
      '/** Filas de la retícula: [y, x1, n1, x2, n2…]: n puntos seguidos desde x, separados HERO_MAP_PASO. */\n'
      f'export const HERO_MAP_FILAS: number[][] = {json.dumps(filas, separators=(",", ":"))};\n'
      '/** Ciudades donde salta una señal; las que llevan `rotulo` muestran su nombre. */\n'
      f'export const HERO_MAP_CIUDADES: {{nombre: string; x: number; y: number; rotulo?: true}}[] = {json.dumps(ciudades, ensure_ascii=False)};\n')
open(os.path.join(AQUI, '..', 'lib', 'radar-hero-map.ts'), 'w').write(ts)
print(total, 'puntos', len(filas), 'filas', round(len(ts) / 1024, 1), 'KB')
