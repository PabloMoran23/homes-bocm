import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const input = process.argv[2] || path.resolve(web, '../../informes/radar-oportunidades-2026-11-14/radar.json');
const source = JSON.parse(fs.readFileSync(input, 'utf8'));
const readGeo = name => JSON.parse(fs.readFileSync(path.join(web, 'public/data', name), 'utf8')).features;
const groups = [
  ['valdecarros', 'proyecto:511/2024/38692', 'Residencial', 'Gestión'],
  ['san-miguel', 'proyecto:135/2020/02142', 'Residencial', 'Gestión'],
  ['paseo-direccion', 'proyecto:135/2025/00088', 'Residencial', 'Planeamiento'],
  ['tribunal-constitucional', 'proyecto:bocm:bocm-2026-05-04-82-90bd02923d4af41f', 'Dotacional', 'Edificación'],
  ['mayor-4', 'proyecto:135/2024/00153', 'Hotelero', 'Planeamiento'],
];
const conciseTitles = {
  'bocm-2026-04-09-76-01926d1360380ae8': 'Tubos Borondo · informe ambiental',
  'bocm-2023-03-16-70-8c42184632241f0f': 'Club Santiago · proyecto de urbanización',
  'bocm-2025-12-19-54-ff46ec580491863a': 'Ronda de Segovia, 95 · plan especial',
  'bocm-2026-05-04-81-d1b4a1ec6aae0073': 'Paseo de las Delicias, 61 · plan especial de protección',
  'bocm-2025-07-16-57-9b418fa82a916267': 'Instalaciones Militares de Campamento · estatutos y bases',
  'bocm-2025-10-02-42-d0772e4500468aa8': 'Santa Cruz de Marcenado, 9 · protección del local',
  'bocm-2026-04-08-38-51df1681ea2d3704': 'Nicolás Morales, 9 · plan especial',
  'bocm-2025-04-16-85-f6842a06d62f6dff': 'Ermita del Santo · iniciativa de gestión',
  'bocm-2025-07-10-58-1c943731146ea819': 'El Cañaveral · estudio de detalle de la parcela M45-B',
  'bocm-2026-04-14-35-b0dffa4ed76542b1': 'Antillón, 19 · informe ambiental',
  'bocm-2025-07-01-53-be26aa740aecabd2': 'Campo de las Naciones · informe ambiental',
  'bocm-2025-11-27-52-ed822d7e1d299081': 'Teleférico de Madrid · renovación',
};
const recordById = new Map(source.candidates.map(record => [record.id, record]));
const used = new Set();
const unique = (items, key) => [...new Map(items.map(item => [key(item), item])).values()];
const normalize = str => String(str || '').normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase();
const districts = readGeo('madrid-distritos.geojson');
const wanted = new Set(source.candidates.map(p => p.id.split('proyecto:')[1]));
wanted.add('135/2024/00408'); // Official expediente for the Tribunal Constitucional.
const geometry = new Map();

function extent(coordinates, bounds) {
  if (typeof coordinates?.[0] === 'number') {
    const [x, y] = coordinates;
    bounds[0] = Math.min(bounds[0], x);
    bounds[1] = Math.min(bounds[1], y);
    bounds[2] = Math.max(bounds[2], x);
    bounds[3] = Math.max(bounds[3], y);
  } else for (const item of coordinates || []) extent(item, bounds);
}

function inRing(ring, x, y) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [a, b] = ring[i], [c, d] = ring[j];
    if ((b > y) !== (d > y) && x < ((c - a) * (y - b)) / (d - b) + a) inside = !inside;
  }
  return inside;
}

function districtAt(x, y) {
  const feature = districts.find(f => {
    const polygons = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
    return polygons.some(rings => inRing(rings[0], x, y) && !rings.slice(1).some(ring => inRing(ring, x, y)));
  });
  return feature?.properties?.nombre || null;
}

for (const feature of readGeo('madrid-sigma-ambitos.geojson')) {
  const id = feature.properties.EXP_TX_NUMERO;
  if (!wanted.has(id) || !['Polygon', 'MultiPolygon'].includes(feature.geometry?.type)) continue;
  const bounds = [Infinity, Infinity, -Infinity, -Infinity];
  extent(feature.geometry.coordinates, bounds);
  const [west, south, east, north] = bounds;
  if (west < -3.95 || east > -3.48 || south < 40.27 || north > 40.66 || west >= east || south >= north) continue;
  const area = (east - west) * (north - south) * 9400;
  if (area > 15 || (geometry.has(id) && geometry.get(id).area >= area)) continue;
  const lng = +((west + east) / 2).toFixed(5);
  const lat = +((south + north) / 2).toFixed(5);
  geometry.set(id, {lng, lat, area, district: districtAt(lng, lat), designation: feature.properties.FIG_TX_ETIQ, layer: feature.properties.sigma_layer_kind});
}

function fact(f) {
  return {
    label: f.etiqueta || f.clave || 'Dato documentado',
    value: String(f.valor || ''),
    url: f.fuente_url || '',
    sourceDate: f.fuente_fecha || null,
    sourceName: f.fuente_nombre || null,
    excerpt: f.extracto || null,
    amount: Number.isFinite(f.valor_numero) ? f.valor_numero : null,
    unit: f.unidad || null,
  };
}

function evidenceMetric(facts, accepts) {
  const matches = facts.filter(f => f.url && f.excerpt && f.amount > 0 && accepts(f));
  const values = new Set(matches.map(f => f.amount));
  return {value: values.size === 1 ? matches[0].amount : null, conflict: values.size > 1};
}

function getUse(records, figures) {
  const value = normalize(records.flatMap(r => r.uses).map(f => f.valor).join(' '));
  const uses = [];
  if (/\bresidencial|\bviviendas? (colectiv|previst|proteg|unifamiliar)/.test(value) || figures.some(f => f.unit === 'viviendas')) uses.push('Residencial');
  if (/hotel|hospedaje/.test(value)) uses.push('Hotelero');
  if (/dotacional|equipamiento/.test(value)) uses.push('Dotacional');
  if (/oficinas|comercial|garaje|terciario/.test(value) && !uses.includes('Hotelero')) uses.push('Terciario');
  if (/industrial/.test(value)) uses.push('Industrial');
  return uses;
}

function getPhase(event, place) {
  const title = normalize(event?.label);
  if (/licencia/.test(title)) return 'Edificación';
  if (/recepcion.*obra|urbanizacion/.test(title)) return 'Urbanización';
  if (/reparcelacion|compensacion|estatutos/.test(title)) return 'Gestión';
  if (place?.layer === 'gestion') return 'Gestión';
  if (place?.layer === 'urbanizacion') return 'Urbanización';
  if (place?.layer === 'tramitados_ad') return 'Planeamiento';
  return 'Sin clasificar';
}

function instrument(records, place) {
  const title = normalize(records[0].title);
  if (title.includes('informe ambiental')) return 'Informe ambiental';
  if (title.includes('reparcelacion')) return 'Reparcelación';
  if (title.includes('proyecto urbanizacion') || place?.layer === 'urbanizacion') return 'Proyecto de urbanización';
  const code = place?.designation || '';
  if (/^PE/.test(code) || title.includes('plan especial')) return 'Plan especial';
  if (/^ED/.test(code) || /estudio (de )?detalle/.test(title)) return 'Estudio de detalle';
  if (/^PP/.test(code) || title.includes('plan parcial')) return 'Plan parcial';
  if (/^MPG/.test(code) || title.includes('plan general')) return 'Plan general';
  return null;
}
function opportunity(id, title, records, editorial) {
  const events = unique(records.flatMap(p => p.events), e => [e.date, normalize(e.label), e.url].join('|'))
    .sort((a, b) => b.date.localeCompare(a.date));
  const figures = unique(records.flatMap(p => p.sizes).map(fact), f => f.label + f.value + f.url);
  const mapId = id === 'tribunal-constitucional' ? '135/2024/00408' : records[0].id.replace(/^proyecto:/, '');
  const place = geometry.get(mapId);
  const recordedUses = getUse(records, figures);
  const uses = [...new Set([editorial?.use, ...recordedUses].filter(Boolean))];
  return {
    id, title, municipality: 'Madrid', district: place?.district || null,
    uses, phase: editorial?.phase || getPhase(events[0], place),
    kind: editorial ? 'Operación agrupada' : 'Expediente',
    designation: place?.designation || null,
    intervention: instrument(records, place),
    hypothesis: editorial?.hypothesis || null,
    lastEvent: events[0].date, summary: records[0].summary || '',
    gaps: unique(records.map(p => p.known_gaps).filter(Boolean), s => s),
    actors: unique(records.flatMap(p => p.actors).map(fact), f => f.value + f.url),
    figures,
    useEvidence: unique(records.flatMap(p => p.uses).map(fact), f => f.label + f.value + f.url),
    homes: id === 'san-miguel' ? {value:null, conflict:false} : evidenceMetric(figures, f => f.unit === 'viviendas' && /^viviendas? (previstas?|totales?|anunciadas)(?:$| en (?:el ambito|valdecarros|la documentacion ambiental)$| tras la aprobacion provisional$)/.test(normalize(f.label))),
    buildable: evidenceMetric(figures, f => f.unit === 'm2' && !/coeficiente|(?:por|\/)\s*m[²2]|m[²2]e\s*\//.test(normalize(f.value + ' ' + f.excerpt)) && /^edificabilidad(?: maxima| total)?$/.test(normalize(f.label))),
    point: place ? {lat: place.lat, lng: place.lng} : null,
    events,
    records: records.map(p => ({id:p.id, number:p.expediente, title:p.title, url:p.url})),
    validation: 'Selección documental pendiente de revalidación',
  };
}
const opportunities = [];
for (const [id, primary, use, phase] of groups) {
  const group = source.shortlist.find(item => item.record_ids.includes(primary));
  if (!group) throw new Error('Missing editorial group ' + id);
  const records = group.record_ids.map(key => recordById.get(key));
  if (records.some(r => !r || used.has(r.id))) throw new Error('Invalid or duplicate editorial record');
  records.forEach(r => used.add(r.id));
  opportunities.push(opportunity(id, group.title, records, {use, phase, hypothesis:group.commercial_hypothesis}));
}
for (const p of source.candidates) {
  if (!used.has(p.id)) opportunities.push(opportunity(p.id, conciseTitles[p.id.split(':').at(-1)] || p.title, [p], null));
}
const output = path.join(web, 'data/radar-pilot.json');
const data = {schemaVersion:2, snapshotDate:source.audit.as_of, territory:'Madrid capital', opportunities};
fs.writeFileSync(output, JSON.stringify(data) + '\n');
console.log(`Radar: ${opportunities.length} results, ${opportunities.filter(p => p.point).length} mapped.`);
