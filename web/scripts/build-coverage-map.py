"""Genera lib/radar-coverage-shapes.ts: provincias de España como trazados SVG
simplificados (Canarias en un recuadro), a partir de data/province-boundaries.json (IGN)."""
import json, math, os

AQUI = os.path.dirname(os.path.abspath(__file__))
src = json.load(open(os.path.join(AQUI, '..', 'data', 'province-boundaries.json')))['provinces']
W, H = 800, 640
LAT0 = math.radians(40)
CANARIAS = {'las-palmas', 'santa-cruz-de-tenerife'}

def proj(lon, lat):
    return lon * math.cos(LAT0), -lat

def simplify(pts, tol):
    # Anillo cerrado: se parte en dos mitades para que el primer y el último punto no coincidan.
    if len(pts) > 4 and pts[0] == pts[-1]:
        mid = len(pts) // 2
        return simplify_open(pts[:mid + 1], tol) + simplify_open(pts[mid:], tol)[1:]
    return simplify_open(pts, tol)

def simplify_open(pts, tol):
    if len(pts) < 4: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1; n = math.hypot(dx, dy) or 1e-12
        best, idx = -1, None
        for i in range(a + 1, b):
            x, y = pts[i]; d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / n
            if d > best: best, idx = d, i
        if idx is not None and best > tol:
            keep[idx] = True; stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]

rings = {}
for key, prov in src.items():
    if key.startswith('territorios'): continue
    g = prov['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    rings[key] = [[proj(lon, lat) for lon, lat in poly[0]] for poly in polys]

def bbox(keys):
    pts = [p for k in keys for ring in rings[k] for p in ring]
    return min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts)

# Península, Baleares, Ceuta y Melilla ocupan el lienzo; Canarias va en un recuadro abajo a la izquierda, algo ampliada.
pad = 12
main = [k for k in rings if k not in CANARIAS]
minx, miny, maxx, maxy = bbox(main)
s = min((W - 2 * pad) / (maxx - minx), (H - 2 * pad) / (maxy - miny))
place = {k: (lambda x, y: (round((x - minx) * s + pad, 1), round((y - miny) * s + pad, 1))) for k in main}
cminx, cminy, cmaxx, cmaxy = bbox(CANARIAS)
cs = s * 1.1
cw, ch = (cmaxx - cminx) * cs, (cmaxy - cminy) * cs
ox, oy = W - pad - 14 - cw, H - pad - 14 - ch
for k in CANARIAS:
    place[k] = lambda x, y: (round((x - cminx) * cs + ox, 1), round((y - cminy) * cs + oy, 1))
box = (ox - 12, oy - 12, ox + cw + 12, oy + ch + 12)

shapes = {}
for key, rs in rings.items():
    to = place[key]
    parts = []
    for ring in rs:
        pts = simplify([to(x, y) for x, y in ring], 0.9)
        area = abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))) / 2
        if len(pts) < 3 or area < 3: continue  # islotes diminutos
        parts.append('M' + 'L'.join(f'{x:g},{y:g}' for x, y in pts) + 'Z')
    if not parts:  # Ceuta y Melilla: el contorno mayor aunque sea pequeño
        ring = max(rs, key=len); pts = [to(x, y) for x, y in ring][::max(1, len(ring) // 12)]
        parts.append('M' + 'L'.join(f'{x:g},{y:g}' for x, y in pts) + 'Z')
    shapes[key] = {'name': src[key]['name'], 'd': ''.join(parts)}

ts = ('// Generado por scripts/build-coverage-map.py a partir de los límites del IGN. No editar a mano.\n'
      f'export const COVERAGE_VIEWBOX = \'0 0 {W} {H}\';\n'
      f'/** Recuadro de Canarias (x1, y1, x2, y2). */\nexport const CANARIAS_BOX = {list(map(lambda v: round(v, 1), box))} as const;\n'
      'export const PROVINCE_SHAPES: Record<string, {name: string; d: string}> = ' + json.dumps(shapes, ensure_ascii=False) + ';\n')
open(os.path.join(AQUI, '..', 'lib', 'radar-coverage-shapes.ts'), 'w').write(ts)
print(len(shapes), 'provincias', round(len(ts) / 1024), 'KB', 'Canarias', box)
