export type RadarFact = {
  label: string;
  value: string;
  url: string;
  sourceDate: string | null;
  sourceName: string | null;
  excerpt: string | null;
  amount: number | null;
  unit: string | null;
};
type RadarMetric = {value: number | null; conflict: boolean};
export type RadarOpportunity = {
  id: string;
  title: string;
  municipality: string;
  municipalityKey?: string;
  /** Distrito (solo Madrid capital), para las zonas por distrito. null = sin distrito conocido. */
  districtKey?: string | null;
  province?: string;
  district: string | null;
  uses: string[];
  phase: string;
  /** Tipo de registro (homes.radar_tipo): urbanistica, obra, actividad, patrimonio, normativa u otro. */
  recordType?: string | null;
  kind: string;
  intervention: string | null;
  reportedType?: string | null;
  designation: string | null;
  hypothesis: string | null;
  lastEvent: string | null;
  /** Rótulo del último hito de la ficha (homes.radar_ficha.hito), el mismo que fecha lastEvent. */
  lastEventLabel?: string | null;
  summary: string;
  gaps: string[];
  actors: RadarFact[];
  figures: RadarFact[];
  useEvidence: RadarFact[];
  homes: RadarMetric;
  buildable: RadarMetric;
  point: {lat: number; lng: number} | null;
  events: {date: string; label: string; text: string; url: string; basis: string; source_date: string | null}[];
  records: {id: string; number: string; title: string; url: string | null}[];
  validation: string;
  /** Campos de la ficha viva de Supabase (homes.radar_ficha). */
  operation?: string | null;
  homesText?: string | null;
  surface?: number | null;
  promoter?: {role: string; name: string} | null;
  builder?: string | null;
  precise?: boolean;
  completeness?: number;
  link?: string | null;
  /** Ficha recortada porque el plan no incluye fichas completas. */
  locked?: boolean;
  /** Último cambio notificable detectado en los últimos 30 días. */
  change?: RadarChange | null;
  /** Etiquetas de contenido (homes.radar_etiqueta): hace:…, viv:…, quien:…, senal:… */
  tags?: string[];
};
export type RadarChange = {
  type: 'nueva_operacion' | 'nuevo_hito' | 'avance_etapa' | 'nuevo_dato';
  detail: Record<string, unknown>;
  detectedAt: string;
};
export type RadarDataset = {schemaVersion: number; snapshotDate: string; territory: string; opportunities: RadarOpportunity[]};

export const RADAR_STAGES = ['Por revisar', 'Investigar', 'Contactar', 'En conversación', 'Descartada'] as const;
export type RadarStage = typeof RADAR_STAGES[number];
export type RadarItem = {
  opportunity_id: string;
  stage: RadarStage;
  note: string;
  next_step?: string;
  due_date?: string | null;
};
export const RADAR_SCOPES = ['novedades', 'operaciones', 'archivo'] as const;
export type RadarScope = typeof RADAR_SCOPES[number];
export type RadarFilters = {
  /** novedades: hito en los últimos 12 meses; operaciones: todo el urbanismo; archivo: todo el catálogo. */
  alcance: RadarScope;
  query: string;
  use: string;
  phase: string;
  followed: boolean;
  scope: 'all' | 'documents';
  district: string;
  province: string;
  municipality: string;
  kind: string;
  intervention: string;
  milestone: string;
  actor: string;
  from: string;
  to: string;
  minHomes: string;
  minBuildable: string;
  /** Tipos de registro separados por comas (RADAR_RECORD_TYPES). Vacío = los de por defecto. */
  recordTypes: string;
  /** Qué se va a hacer (etiqueta hace:…). */
  work: string;
  /** Tipo de vivienda (viv:…). */
  housing: string;
  /** Quién promueve (quien:…). */
  promoterKind: string;
  /** Señal de negocio (senal:…). */
  signal: string;
  withActor: boolean;
  mapped: boolean;
};
export type RadarSearch = {id: string; name: string; filters: RadarFilters};
export type RadarSort = 'date' | 'homes' | 'buildable' | 'title' | 'completeness';

export const EMPTY_FILTERS: RadarFilters = {
  alcance: 'novedades', query: '', use: '', phase: '', followed: false, scope: 'all', district: '', province: '', municipality: '', kind: '', intervention: '',
  milestone: '', actor: '', from: '', to: '', minHomes: '', minBuildable: '', recordTypes: '', work: '', housing: '', promoterKind: '', signal: '',
  withActor: false, mapped: false,
};

/**
 * Tipo de registro de cada ficha (lista cerrada; analisis/tipo/guia_tipos.md). Nada se oculta:
 * sin filtro se ven, y avisan, las operaciones urbanísticas y las licencias u obras; el resto se
 * elige en el filtro «Tipo» y una búsqueda guardada avisa de los tipos que tenga marcados.
 */
export const RADAR_RECORD_TYPES = {
  urbanistica: 'Operación urbanística', obra: 'Licencia u obra', actividad: 'Actividad o medio ambiente',
  patrimonio: 'Patrimonio o suelo público', normativa: 'Normativa general', otro: 'Otro trámite municipal',
} as const;
export type RadarRecordType = keyof typeof RADAR_RECORD_TYPES;
export const DEFAULT_RECORD_TYPES: RadarRecordType[] = ['urbanistica', 'obra'];

/** Tipos que entran sin filtro: en el archivo todos; si no, operaciones urbanísticas y licencias u obras. */
export function defaultRecordTypes(alcance: RadarScope): RadarRecordType[] {
  return alcance === 'archivo' ? Object.keys(RADAR_RECORD_TYPES) as RadarRecordType[] : DEFAULT_RECORD_TYPES;
}

/** Tipos elegidos en unos filtros (vacío = los de por defecto de su alcance). */
export function selectedRecordTypes(filters: Pick<RadarFilters, 'recordTypes' | 'alcance'>): RadarRecordType[] {
  const values = filters.recordTypes.split(',').filter((v): v is RadarRecordType => v in RADAR_RECORD_TYPES);
  return values.length ? values : defaultRecordTypes(filters.alcance);
}

/** Valor del filtro para un conjunto de tipos: '' si son los de por defecto del alcance o ninguno. */
export function recordTypesValue(types: RadarRecordType[], alcance: RadarScope): string {
  const ordered = (Object.keys(RADAR_RECORD_TYPES) as RadarRecordType[]).filter(t => types.includes(t));
  return !ordered.length || ordered.join(',') === defaultRecordTypes(alcance).join(',') ? '' : ordered.join(',');
}

export function recordTypeLabel(value: string | null | undefined): string | null {
  return value ? (RADAR_RECORD_TYPES as Record<string, string>)[value] || null : null;
}

/** Etiquetas de contenido: grupo de filtro → prefijo y valores en el orden en que se muestran. */
export const RADAR_TAGS = {
  work: {prefix: 'hace', values: {
    nuevo_desarrollo: 'Nuevo desarrollo', reclasificacion: 'Reclasificación de suelo', cambio_uso: 'Cambio de uso',
    mas_edificabilidad: 'Más edificabilidad', regeneracion: 'Regeneración y rehabilitación', ordenacion_parcela: 'Ordenación de parcela',
    implantacion_actividad: 'Implantación de actividad u hospedaje', actividad_economica: 'Industria, logística y terciario',
    equipamiento: 'Equipamientos', gestion_suelo: 'Gestión y urbanización', proteccion_patrimonio: 'Protección del patrimonio',
    obra_publica: 'Obra pública', planeamiento_general: 'Planeamiento general', ajuste_normativo: 'Ajustes normativos',
    obra_nueva: 'Obra nueva', obra_en_edificio: 'Obra en edificio', obra_terminada: 'Obra terminada (1.ª ocupación)', demolicion: 'Demolición',
  }},
  housing: {prefix: 'viv', values: {protegida: 'Protegida', unifamiliar: 'Unifamiliar', colectiva: 'Colectiva'}},
  promoterKind: {prefix: 'quien', values: {
    privado: 'Empresa', publico: 'Administración pública', junta_compensacion: 'Junta de compensación', cooperativa: 'Cooperativa',
  }},
  signal: {prefix: 'senal', values: {venta_suelo: 'Venta de suelo', licitacion_obra: 'Licitación de obra', junta_constituida: 'Junta de compensación constituida'}},
} as const satisfies Record<string, {prefix: string; values: Record<string, string>}>;
export type RadarTagGroup = keyof typeof RADAR_TAGS;
export const RADAR_TAG_GROUPS = Object.keys(RADAR_TAGS) as RadarTagGroup[];

export function tagLabel(group: RadarTagGroup, value: string): string {
  return (RADAR_TAGS[group].values as Record<string, string>)[value] || value;
}

/** Filtros que solo usan los planes con `advancedFilters`. */
export const ADVANCED_FILTERS = ['work', 'housing', 'promoterKind', 'signal', 'minHomes', 'minBuildable', 'from', 'to', 'withActor', 'milestone', 'actor'] as const;

/** Deja solo los filtros básicos (el resto vuelve a su valor vacío). */
export function basicFilters(filters: RadarFilters): RadarFilters {
  const result = {...filters};
  for (const key of ADVANCED_FILTERS) (result as Record<string, unknown>)[key] = EMPTY_FILTERS[key];
  return result;
}

/** Etiquetas «qué se hace» de una ficha, ya traducidas. */
export function workLabels(tags: string[] | undefined): string[] {
  return (tags || []).filter(tag => tag.startsWith('hace:') && tag !== 'hace:no_urbanistico').map(tag => tagLabel('work', tag.slice(5)));
}

/**
 * Enlace a la fuente que se enseña al cliente, o null.
 * - Las vistas previas de los tablones Gestiona (`*.sedelectronica.es/preview-document/<uuid>`)
 *   responden 200 con «Página deshabilitada» en cuanto el documento sale del tablón
 *   (auditoría del 5-dic-2026: 409 de 1.074 rotas). No se enseñan nunca.
 * - El visor de Madrid en www-s.madrid.es redirige a «servicio no disponible»; la misma
 *   ficha carga en servpub.madrid.es. Ahí `%26` (un & codificado) da error: se decodifica.
 */
export function sourceUrl(value: string | null | undefined) {
  const url = typeof value === 'string' ? value.trim() : '';
  if (!url || /\/preview-document\//i.test(url)) return null;
  if (/^https?:\/\/(www-s|servpub)\.madrid\.es\/VSURB_WBVISOR\//i.test(url)) {
    return url.replace(/^https?:\/\/(www-s|servpub)\.madrid\.es\//i, 'https://servpub.madrid.es/').replaceAll('%26', '&');
  }
  return url;
}

export function safeUrl(url: string | null | undefined) {
  try {
    const value = new URL(url || '');
    return ['https:', 'http:'].includes(value.protocol) ? value.href : null;
  } catch {
    return null;
  }
}

export function validItem(input: unknown): input is RadarItem {
  if (!input || typeof input !== 'object') return false;
  const item = input as RadarItem;
  return typeof item.opportunity_id === 'string' && item.opportunity_id.length > 0 && item.opportunity_id.length <= 100
    && RADAR_STAGES.includes(item.stage) && typeof item.note === 'string' && item.note.length <= 4000
    && (item.next_step === undefined || (typeof item.next_step === 'string' && item.next_step.length <= 500))
    && (item.due_date == null || (typeof item.due_date === 'string' && validDate(item.due_date)));
}

function validDate(value: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || value < '0001-01-01') return false;
  const time = new Date(value);
  return Number.isFinite(time.getTime()) && time.toISOString().slice(0, 10) === value;
}

export function readFilters(input: unknown): RadarFilters | null {
  if (!input || typeof input !== 'object') return null;
  const value = input as Partial<RadarFilters>;
  const result = {...EMPTY_FILTERS};
  for (const key of ['query', 'use', 'phase', 'district', 'province', 'municipality', 'kind', 'intervention', 'milestone', 'actor', 'from', 'to', 'minHomes', 'minBuildable', 'recordTypes', 'work', 'housing', 'promoterKind', 'signal'] as const) {
    const field = value[key];
    if (field === undefined) continue;
    if (typeof field !== 'string' || field.length > 200) return null;
    if (field && ['from', 'to'].includes(key) && !validDate(field)) return null;
    if (field && ['minHomes', 'minBuildable'].includes(key) && !/^\d{1,9}$/.test(field)) return null;
    if (field && (RADAR_TAG_GROUPS as string[]).includes(key) && !/^[a-z_]{1,40}$/.test(field)) return null;
    if (field && key === 'recordTypes' && !field.split(',').every(v => v in RADAR_RECORD_TYPES)) return null;
    result[key] = field;
  }
  for (const key of ['followed', 'withActor', 'mapped'] as const) {
    if (value[key] === undefined) continue;
    if (typeof value[key] !== 'boolean') return null;
    result[key] = value[key];
  }
  if (value.scope !== undefined && value.scope !== 'all' && value.scope !== 'documents') return null;
  result.scope = value.scope ?? 'all';
  if (value.alcance !== undefined && !RADAR_SCOPES.includes(value.alcance)) return null;
  result.alcance = value.alcance ?? 'novedades';
  return result;
}

export function validSearch(input: unknown): RadarSearch | null {
  if (!input || typeof input !== 'object') return null;
  const value = input as RadarSearch;
  const filters = readFilters(value.filters);
  if (typeof value.id !== 'string' || !value.id || value.id.length > 100 || typeof value.name !== 'string' || !value.name.trim() || value.name.length > 80 || !filters) return null;
  return {id: value.id, name: value.name, filters};
}

export function normalize(text: string) {
  return text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLocaleLowerCase('es');
}

function terms(query: string) {
  return normalize(query.trim()).split(/\s+/).filter(Boolean);
}

function containsTerms(text: string, words: string[]) {
  return words.every(word => text.includes(word));
}

type SearchIndex = {text: string; documents: {fact: RadarFact; text: string}[]};
const searchIndexes = new WeakMap<RadarOpportunity, SearchIndex>();

function searchIndex(opportunity: RadarOpportunity): SearchIndex {
  const existing = searchIndexes.get(opportunity);
  if (existing) return existing;
  const documents = [...opportunity.useEvidence, ...opportunity.actors, ...opportunity.figures]
    .flatMap(fact => fact.excerpt && safeUrl(fact.url) ? [{fact, text: normalize(fact.excerpt)}] : []);
  const text = normalize([
    opportunity.title, opportunity.municipality, opportunity.province || '', opportunity.district || '',
    ...opportunity.uses, opportunity.phase, opportunity.intervention || '', opportunity.reportedType || '', opportunity.designation || '',
    ...opportunity.records.map(record => record.number + ' ' + record.title),
    ...opportunity.actors.map(actor => actor.value), opportunity.summary,
  ].join(' '));
  const value = {documents, text};
  searchIndexes.set(opportunity, value);
  return value;
}

export function documentMatches(opportunity: RadarOpportunity, query: string) {
  const words = terms(query);
  if (!words.length) return [];
  return searchIndex(opportunity).documents.filter(document => containsTerms(document.text, words)).map(document => document.fact);
}

export function milestone(label: string) {
  const value = normalize(label);
  if (/aprobacion definitiva/.test(value)) return 'Aprobación definitiva';
  if (/aprobacion provisional/.test(value)) return 'Aprobación provisional';
  if (/aprobacion inicial/.test(value)) return 'Aprobación inicial';
  if (/publicacion/.test(value)) return 'Publicación';
  if (/informacion publica/.test(value)) return 'Información pública';
  if (/reparcelacion/.test(value)) return 'Reparcelación';
  if (/urbanizacion|recepcion.*obra/.test(value)) return 'Urbanización';
  if (/licencia/.test(value)) return 'Tramitación de licencia';
  return 'Otros hitos';
}

export function filterRadar(opportunities: RadarOpportunity[], f: RadarFilters, items: Record<string, RadarItem>) {
  const words = terms(f.query);
  const actorWords = terms(f.actor);
  return opportunities.filter(opportunity => {
    if (f.province && f.province !== opportunity.province) return false;
    if (f.municipality && f.municipality !== opportunity.municipalityKey) return false;
    if (f.use && !opportunity.uses.includes(f.use)) return false;
    if (f.phase && f.phase !== opportunity.phase) return false;
    if (f.district && f.district !== (opportunity.district || 'Sin distrito')) return false;
    if (f.kind && f.kind !== opportunity.kind) return false;
    if (f.intervention && f.intervention !== opportunity.intervention) return false;
    for (const group of RADAR_TAG_GROUPS) {
      if (f[group] && !(opportunity.tags || []).includes(`${RADAR_TAGS[group].prefix}:${f[group]}`)) return false;
    }
    if (f.followed && !items[opportunity.id]) return false;
    if (f.withActor && !opportunity.actors.length) return false;
    if (f.mapped && !opportunity.point) return false;
    if (actorWords.length && !opportunity.actors.some(actor => containsTerms(normalize(actor.value), actorWords))) return false;
    if (f.minHomes && (opportunity.homes.value === null || opportunity.homes.value < Number(f.minHomes))) return false;
    if (f.minBuildable && (opportunity.buildable.value === null || opportunity.buildable.value < Number(f.minBuildable))) return false;
    if ((f.from || f.to || f.milestone) && !opportunity.events.some(event =>
      (!f.from || event.date >= f.from) && (!f.to || event.date <= f.to) && (!f.milestone || milestone(event.label) === f.milestone))) return false;
    if (!words.length) return f.scope !== 'documents' || searchIndex(opportunity).documents.length > 0;
    const index = searchIndex(opportunity);
    return (f.scope !== 'documents' && containsTerms(index.text, words))
      || index.documents.some(document => containsTerms(document.text, words));
  });
}

const spanish = new Intl.Collator('es');
export function sortRadar(opportunities: RadarOpportunity[], sort: RadarSort) {
  return [...opportunities].sort((a, b) => {
    if (sort === 'title') return spanish.compare(a.title, b.title);
    if (sort === 'homes' || sort === 'buildable') {
      const difference = (b[sort].value ?? -1) - (a[sort].value ?? -1);
      if (difference) return difference;
    }
    return (b.lastEvent || '').localeCompare(a.lastEvent || '') || spanish.compare(a.title, b.title) || spanish.compare(a.id, b.id);
  });
}

export function radarCsv(opportunities: RadarOpportunity[], items: Record<string, RadarItem>) {
  const cell = (value: string) => '"' + (/^[\s]*[=+@\-]|^[\t\r\n]/.test(value) ? "'" + value : value).replace(/"/g, '""') + '"';
  const header = ['Actuación', 'Provincia', 'Municipio', 'Distrito', 'Tipo de registro', 'Instrumento', 'Usos', 'Etapa', 'Viviendas totales', 'Detalle de viviendas', 'Superficie m²', 'Edificabilidad m²', 'Último hito', 'Fecha del hito', 'Actor documentado', 'Papel del actor', 'Seguimiento', 'Siguiente paso', 'Fecha objetivo', 'Nota', 'Fuente', 'Verificación', 'Resumen'];
  const rows = opportunities.map(o => [
    o.title, o.province || '', o.municipality, o.district || '', o.kind, o.intervention || '', o.uses.join(', '), o.phase,
    String(o.homes.value ?? ''), o.homesText || '', String(o.surface ?? ''), String(o.buildable.value ?? ''), o.events[0]?.label || '', o.lastEvent || '',
    o.actors[0]?.value || '', o.actors[0]?.label || '', items[o.id]?.stage || '', items[o.id]?.next_step || '',
    items[o.id]?.due_date || '', items[o.id]?.note || '', o.link || o.events[0]?.url || '', o.validation, o.summary,
  ]);
  return '\uFEFF' + [header, ...rows].map(row => row.map(cell).join(',')).join('\r\n');
}

export type RadarPlace = {slug: string; name: string; province: string; total: number; recent: number};
export type RadarCatalogInfo = {
  updatedAt: string | null;
  total: number;
  recent: number;
  /** Licencias que se pueden buscar (todas las que tenemos). */
  licenses?: number | null;
  provinces: {name: string; total: number; recent: number}[];
  municipalities: RadarPlace[];
  /** Distritos de Madrid capital (se eligen como zona en lugar de la ciudad entera). */
  districts: {slug: string; name: string; total: number; recent: number}[];
  uses: string[];
  instruments: string[];
  /** Recuento de operaciones por etiqueta (todas / novedades). */
  tags: Record<string, {total: number; recent: number}>;
};
export type RadarPoint = {
  id: string; title: string; lat: number; lng: number; phase: string; precise: boolean; municipality: string; homes: number | null;
  recordType?: string | null;
};
/** Lo que el plan del usuario permite en la consulta actual. */
export type RadarAccess = {
  plan: string;
  signedIn: boolean;
  /** Sin cuenta o sin zona elegida: solo la primera página y tarjetas resumidas. */
  showcase: boolean;
  fullCards: boolean;
  /** Zona contratada aplicada a la búsqueda. */
  zones: {type: string; value: string}[];
  scope: RadarScope;
  scopeLimited: boolean;
};
export type RadarSearchPage = {
  access?: RadarAccess;
  rows: RadarOpportunity[];
  points: RadarPoint[];
  count: number;
  page: number;
  pageSize: number;
  phaseCounts: Record<string, number>;
  summary: {municipalities: number; withHomes: number; withPromoter: number; located: number};
  /** Licencias que encajan con la misma búsqueda (texto, zona o dirección). */
  licenses?: RadarLicensePage | null;
};

/** Búsqueda por dirección: punto, radio en metros y texto de la dirección elegida. */
export type RadarNear = {lat: number; lng: number; radius: number; label: string};
export const NEAR_RADII = [300, 500, 1000, 2000] as const;

export function readNear(value: unknown): RadarNear | null {
  if (!value || typeof value !== 'object') return null;
  const v = value as Record<string, unknown>;
  const lat = Number(v.lat), lng = Number(v.lng), radius = Number(v.radius);
  if (!Number.isFinite(lat) || !Number.isFinite(lng) || lat < 27 || lat > 44.5 || lng < -18.5 || lng > 5) return null;
  if (!(NEAR_RADII as readonly number[]).includes(radius)) return null;
  const label = typeof v.label === 'string' ? v.label.slice(0, 200) : '';
  return {lat, lng, radius, label};
}

/** Licencia del buscador (todas las que tenemos, no solo las que son operaciones del radar). */
export type RadarLicense = {
  id: string;
  title: string;
  type: string | null;
  use: string | null;
  procedure: string | null;
  address: string | null;
  district: string | null;
  municipality: string | null;
  municipalityKey: string | null;
  province: string | null;
  date: string | null;
  lat: number | null;
  lng: number | null;
  /** Titular (solo empresas y entidades). Solo con fichas completas. */
  holder: string | null;
  projectId: string | null;
};
export type RadarLicensePoint = {id: string; title: string; lat: number; lng: number; type: string | null; date: string | null};
export type RadarLicensePage = {count: number; more: boolean; page: number; pageSize: number; rows: RadarLicense[]; points: RadarLicensePoint[]};
