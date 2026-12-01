// Límites por plan del radar: lo que más cuesta si falla (dar gratis lo de pago
// o quitar a quien paga). Se ejecuta con el acceso abierto cerrado
// (NEXT_PUBLIC_RADAR_ABIERTO=0) y, en un proceso hijo, abierto.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {register} from 'node:module';
import {fileURLToPath} from 'node:url';

const OPEN = process.argv.includes('--abierto');
process.env.NEXT_PUBLIC_RADAR_ABIERTO = OPEN ? '1' : '0';
process.env.NEXT_PUBLIC_SUPABASE_URL ||= 'http://localhost:54321';
process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ||= 'anon';
register(new URL('./radar-test-loader.mjs', import.meta.url).href, import.meta.url);

const plans = await import('../lib/radar-plans.ts');
const account = await import('../lib/radar-server/account.ts');
const {basicFilters, readFilters, EMPTY_FILTERS, ADVANCED_FILTERS} = await import('../lib/radar.ts');
const {RADAR_PLANS, radarPlan, effectiveFrequency, OPEN_ACCESS} = plans;
const {effectivePlan, zonesForPlan, validZones, validFrequency, zoneQuery, allowedScope, isShowcase} = account;

const DAY = 86_400_000;
const future = new Date(Date.now() + 10 * DAY).toISOString();
const past = new Date(Date.now() - DAY).toISOString();
const acct = (plan, estado = 'activa', periodoFin = null, equipo = null) => ({plan, estado, periodoFin, equipo});
const owner = (plan, estado = 'activa', periodoFin = null) => ({titularEmail: 'titular@example.com', plan, estado, periodoFin});

if (OPEN) {
  // ---- Acceso abierto: toda cuenta con sesión tiene Equipo; sin sesión, gratis.
  assert.equal(OPEN_ACCESS, true);
  assert.equal(effectivePlan(acct('gratis')).id, 'equipo');
  assert.equal(effectivePlan(acct('profesional', 'cancelada', past)).id, 'equipo');
  assert.equal(effectivePlan(null).id, 'gratis');
  console.log('Radar planes (acceso abierto): toda cuenta con sesión usa Equipo; sin sesión, Gratis.');
  process.exit(0);
}

assert.equal(OPEN_ACCESS, false);

// ---- Catálogo de planes: precios y límites que se venden.
const {gratis, profesional, equipo} = RADAR_PLANS;
assert.deepEqual([gratis.price, profesional.price, equipo.price], [0, 39, 149]);
assert.equal(gratis.maxPortfolio, 3, 'gratis: 3 proyectos con ficha completa');
assert.equal(gratis.fullCards, false);
assert.equal(gratis.advancedFilters, false, 'gratis: solo filtros básicos');
assert.equal(gratis.exportRows, 0);
assert.equal(gratis.searchAlerts, false);
assert.deepEqual(gratis.alerts, ['nunca', 'semanal'], 'gratis: solo resumen semanal');
assert.equal(gratis.users, 1);
assert.deepEqual(profesional.zone, {type: 'municipio', max: 5}, 'profesional: 5 municipios (en Madrid capital, distritos)');
assert.equal(profesional.advancedFilters && profesional.fullCards, true);
assert.equal(profesional.users, 1);
assert.equal(equipo.zone.type, 'nacional', 'equipo: toda España');
assert.equal(equipo.users, 5, 'equipo: 5 usuarios');
assert.ok(!gratis.scopes.includes('archivo') && profesional.scopes.includes('archivo'));
assert.equal(radarPlan('empresa').id, 'gratis', 'un plan desconocido o antiguo nunca da acceso de pago');
assert.equal(radarPlan(null).id, 'gratis');

// ---- Frecuencia de avisos según plan.
assert.equal(effectiveFrequency(gratis, 'diaria'), 'semanal', 'al bajar a gratis, el diario pasa a semanal');
assert.equal(effectiveFrequency(profesional, 'inmediata'), 'diaria');
assert.equal(effectiveFrequency(gratis, 'nunca'), 'nunca');
assert.equal(validFrequency(gratis, 'diaria'), null);
assert.equal(validFrequency(profesional, 'diaria'), 'diaria');

// ---- Plan efectivo de una suscripción.
assert.equal(effectivePlan(null).id, 'gratis');
assert.equal(effectivePlan(acct('profesional')).id, 'profesional');
assert.equal(effectivePlan(acct('profesional', 'prueba', future)).id, 'profesional');
assert.equal(effectivePlan(acct('profesional', 'cancelada', future)).id, 'profesional', 'cancelada: se mantiene hasta fin de periodo');
assert.equal(effectivePlan(acct('profesional', 'cancelada', past)).id, 'gratis', 'cancelada y vencida: gratis');
assert.equal(effectivePlan(acct('equipo', 'impago', past)).id, 'gratis', 'impago vencido: gratis');
assert.equal(effectivePlan(acct('equipo', 'impago', future)).id, 'equipo');
assert.equal(effectivePlan(acct('equipo', 'cancelada', null)).id, 'gratis', 'cancelada sin fecha: gratis');

// ---- Herencia del plan de equipo.
assert.equal(effectivePlan(acct('gratis', 'activa', null, owner('equipo'))).id, 'equipo', 'miembro hereda Equipo');
assert.equal(effectivePlan(acct('profesional', 'activa', null, owner('equipo'))).id, 'equipo', 'Equipo es mejor que su Profesional');
assert.equal(effectivePlan(acct('gratis', 'activa', null, owner('equipo', 'cancelada', past))).id, 'gratis', 'titular vencido: el miembro vuelve a su plan');
assert.equal(effectivePlan(acct('profesional', 'activa', null, owner('equipo', 'impago', past))).id, 'profesional');
assert.equal(effectivePlan(acct('gratis', 'activa', null, owner('equipo', 'cancelada', future))).id, 'equipo', 'titular cancelado en periodo: se mantiene');
assert.equal(effectivePlan(acct('gratis', 'activa', null, owner('profesional'))).id, 'gratis', 'Profesional es de 1 usuario: no se hereda');
assert.equal(effectivePlan(acct('equipo', 'activa', null, owner('equipo'))).id, 'equipo');

// ---- Zonas.
const zones = [{type: 'provincia', value: 'Madrid'}, {type: 'municipio', value: 'getafe'}, {type: 'municipio', value: 'madrid'}, {type: 'distrito', value: 'chamberi'}];
assert.deepEqual(zonesForPlan(profesional, zones), [{type: 'municipio', value: 'getafe'}, {type: 'distrito', value: 'chamberi'}],
  'profesional: municipios y distritos; Madrid capital entera y provincias no cuentan');
assert.deepEqual(zonesForPlan(equipo, zones), [], 'equipo no restringe zona');
const six = ['a', 'b', 'c', 'd', 'e', 'f'].map(value => ({type: 'municipio', value}));
assert.equal(validZones(profesional, six), null, 'no se pueden guardar 6 municipios en Profesional');
assert.equal(validZones(profesional, [...six.slice(0, 4), {type: 'distrito', value: 'centro'}, {type: 'distrito', value: 'retiro'}]), null,
  'los distritos cuentan como municipios');
assert.ok(validZones(profesional, [...six.slice(0, 5), {type: 'provincia', value: 'Madrid'}]), 'se conservan las de otro tipo');
assert.ok(validZones(equipo, zones));
assert.equal(validZones(gratis, 'x'), null);

const viewer = (plan, zonas = [], extra = {}) => ({user: {id: 'u', email: 'u@example.com'}, account: {zonas, ...extra}, plan: RADAR_PLANS[plan]});
assert.deepEqual(zoneQuery(viewer('profesional', zones)), {zonaMunicipios: ['getafe'], zonaDistritos: ['chamberi']});
assert.equal(zoneQuery(viewer('equipo', zones)), null);
assert.equal(isShowcase(viewer('profesional', [])), true, 'profesional sin zona elegida: escaparate');
assert.equal(isShowcase(viewer('profesional', zones)), false);
assert.equal(isShowcase({user: null, account: null, plan: gratis}), true);
assert.equal(allowedScope(viewer('gratis'), 'archivo'), 'novedades', 'gratis no ve el archivo');
assert.equal(allowedScope(viewer('profesional'), 'archivo'), 'archivo');

// ---- Filtros básicos: el plan gratis no puede usar los avanzados.
const advanced = readFilters({
  ...EMPTY_FILTERS, query: 'parcela', province: 'Madrid', municipality: 'getafe', use: 'Residencial', phase: 'Aprobación',
  minHomes: '50', minBuildable: '1000', from: '2026-01-01', to: '2026-06-30', withActor: true, actor: 'Promotora', milestone: 'Aprobación definitiva',
});
assert.ok(advanced, 'filtros de prueba válidos');
const basic = basicFilters(advanced);
for (const key of ADVANCED_FILTERS) assert.deepEqual(basic[key], EMPTY_FILTERS[key], `gratis: ${key} vuelve a vacío`);
for (const key of ['query', 'province', 'municipality', 'use', 'phase']) assert.equal(basic[key], advanced[key], `gratis conserva ${key}`);
assert.notEqual(advanced.minHomes, '', 'basicFilters no modifica el original');

// ---- /api/radar: ficha completa solo de los proyectos seguidos en gratis.
const {POST} = await import('../app/api/radar/route.ts');
const opportunity = (id, province, municipalityKey = 'getafe') => ({
  id, province, municipalityKey, summary: 'Resumen largo '.repeat(30), homes: {value: 120, conflict: false},
  buildable: {value: 9000, conflict: false}, promoter: 'Promotora S.A.', actors: [{name: 'Promotora'}], figures: [{label: 'Viviendas'}],
  gaps: [], useEvidence: [], homesText: '120', surface: 1, builder: null, link: 'https://example.com',
  events: [{date: '2026-01-01', label: 'Aprobación', url: 'https://example.com/a', text: 'texto'}, {date: '2026-02-01', label: 'Otro', url: 'https://example.com/b', text: 't'}],
  records: [{id: 'r', url: 'https://example.com/r'}],
});
const records = Object.fromEntries(['p1', 'p2', 'p3', 'p4', 'p5'].map(id => [id, opportunity(id, id === 'p5' ? 'Toledo' : 'Madrid', id === 'p5' ? 'toledo' : 'getafe')]));
records.m1 = opportunity('m1', 'Madrid', 'madrid');
records.m2 = opportunity('m2', 'Madrid', 'madrid');
const districts = {m1: 'chamberi', m2: 'centro'};
const stored = (plan, items, extra = {}) => ({
  userId: 'u1', email: 'u1@example.com', plan, estado: 'activa', periodoFin: null, stripeCustomerId: null, stripeSubscriptionId: null,
  zonas: [], avisoFrecuencia: 'semanal', ultimoEnvioAt: null, bajaToken: 't', avisosSinLeer: 0, equipo: null, items, ...extra,
});

let current = null;
globalThis.__radarTest = {
  get user() { return current ? {id: current.userId, email: current.email} : null; },
  records,
  searchCalls: [],
  async rpc(name, args) {
    if (name === 'radar_cuenta') return current;
    if (name === 'radar_espacio') return {items: current.items.map(id => ({opportunity_id: id})), busquedas: []};
    if (name === 'radar_distritos') return Object.fromEntries(Object.entries(districts).filter(([id]) => args.p_ids.includes(id)));
    throw new Error(`rpc inesperada: ${name}`);
  },
};
const call = async body => {
  const response = await POST(new Request('http://localhost/api/radar', {method: 'POST', body: JSON.stringify(body)}));
  return {status: response.status, body: await response.json()};
};
const full = o => o.locked !== true && o.promoter === 'Promotora S.A.' && o.homes.value === 120 && o.events.length === 2;
const locked = o => o.locked === true && o.promoter === null && o.homes.value === null && o.records.every(r => r.url === null);

// Sin sesión: todo redactado.
current = null;
assert.ok(locked((await call({action: 'detail', id: 'p1'})).body), 'anónimo: ficha resumida');

// Gratis siguiendo p1..p4: solo los 3 primeros (maxPortfolio) se ven completos.
current = stored('gratis', ['p1', 'p2', 'p3', 'p4']);
assert.ok(full((await call({action: 'detail', id: 'p1'})).body), 'gratis: ficha completa de un proyecto seguido');
assert.ok(locked((await call({action: 'detail', id: 'p4'})).body), 'gratis: el 4.º seguido no tiene ficha completa');
assert.ok(locked((await call({action: 'detail', id: 'p5'})).body), 'gratis: un proyecto no seguido, resumido');
const recordsRes = await call({action: 'records', ids: ['p1', 'p5']});
assert.deepEqual(recordsRes.body.map(o => full(o)), [true, false]);
// La lista de seguidos que manda el cliente no da fichas completas.
let search = await call({action: 'search', filters: {...EMPTY_FILTERS, minHomes: '50', from: '2026-01-01'}, followed: ['p5']});
assert.equal(search.status, 200);
assert.ok(locked(search.body.rows.find(o => o.id === 'p5')), 'gratis: «followed» del cliente no desbloquea');
assert.ok(full(search.body.rows.find(o => o.id === 'p2')));
const sentFilters = globalThis.__radarTest.searchCalls.at(-1)[0];
assert.equal(sentFilters.minHomes, '', 'gratis: el servidor quita los filtros avanzados antes de buscar');
assert.equal(sentFilters.from, '');
assert.equal(search.body.access.fullCards, false);
assert.equal((await call({action: 'export', filters: EMPTY_FILTERS})).status, 403, 'gratis: sin exportación');

// Profesional con Getafe y el distrito de Chamberí: completas dentro de su zona, resumidas fuera.
current = stored('profesional', [], {zonas: [{type: 'municipio', value: 'getafe'}, {type: 'distrito', value: 'chamberi'}]});
assert.ok(full((await call({action: 'detail', id: 'p1'})).body), 'profesional: completa en su municipio');
assert.ok(locked((await call({action: 'detail', id: 'p5'})).body), 'profesional: resumida fuera de su zona');
assert.ok(full((await call({action: 'detail', id: 'm1'})).body), 'profesional: completa en su distrito de Madrid');
assert.ok(locked((await call({action: 'detail', id: 'm2'})).body), 'profesional: resumida en otro distrito de Madrid');
search = await call({action: 'search', filters: {...EMPTY_FILTERS, minHomes: '50'}});
assert.equal(globalThis.__radarTest.searchCalls.at(-1)[0].minHomes, '50', 'profesional conserva filtros avanzados');
assert.deepEqual(globalThis.__radarTest.searchCalls.at(-1)[5], {zonaMunicipios: ['getafe'], zonaDistritos: ['chamberi']}, 'la búsqueda se limita a su zona');

// Profesional sin zona elegida: nada completo y sin exportar (no ve toda España).
current = stored('profesional', [], {zonas: []});
assert.ok(locked((await call({action: 'detail', id: 'p1'})).body), 'profesional sin zona: ficha resumida');
assert.equal((await call({action: 'export', filters: EMPTY_FILTERS})).status, 403, 'profesional sin zona: sin exportación');
search = await call({action: 'search', filters: EMPTY_FILTERS, map: true});
assert.ok(search.body.rows.every(o => o.locked), 'profesional sin zona: resultados resumidos');

// Redirecciones tras entrar: solo rutas propias.
const {safeNext} = await import('../lib/auth/routes.ts');
for (const bad of ['//evil.com', '/\\evil.com', '/\t/evil.com', '/\n/evil.com', 'https://evil.com', '/%09/evil.com'.replace('%09', '\t')]) {
  assert.equal(safeNext(bad), '/radar', `safeNext rechaza ${JSON.stringify(bad)}`);
}
assert.equal(safeNext('/radar?o=abc'), '/radar?o=abc');
assert.equal(safeNext('/cuenta'), '/cuenta');

// Miembro de un equipo: hereda Equipo, todo completo en toda España.
current = stored('gratis', [], {equipo: owner('equipo')});
assert.ok(full((await call({action: 'detail', id: 'p5'})).body), 'miembro de Equipo: ficha completa en toda España');
current = stored('gratis', [], {equipo: owner('equipo', 'cancelada', past)});
assert.ok(locked((await call({action: 'detail', id: 'p5'})).body), 'equipo vencido: el miembro vuelve a gratis');

console.log('Radar planes: precios, límites, plan efectivo, herencia de equipo, zonas, filtros básicos y fichas completas verificados.');

// El mismo código con el acceso abierto.
execFileSync(process.execPath, ['--disable-warning=ExperimentalWarning', fileURLToPath(import.meta.url), '--abierto'], {stdio: 'inherit'});
