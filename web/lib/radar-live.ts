import 'server-only';

import {createClient, type SupabaseClient} from '@supabase/supabase-js';
import type {
  RadarCatalogInfo, RadarChange, RadarFact, RadarFilters, RadarLicensePage, RadarNear, RadarOpportunity, RadarPoint, RadarSearchPage, RadarSort,
} from '@/lib/radar';
import {sourceUrl} from '@/lib/radar';

/** Forma de homes.radar_tarjeta(): una ficha resumida de homes.radar_ficha. */
type Card = {
  id: string; titulo: string; operacion: string | null; clase: string;
  municipio: string | null; municipioSlug: string | null; provincia: string | null;
  lat: number | null; lng: number | null; ubicacionExacta: boolean;
  etapa: string; instrumento: string | null; usos: string[] | null;
  viviendas: number | null; viviendasTexto: string | null; superficieM2: number | null; edificabilidadM2: number | null;
  promotor: string | null; promotorRol: string | null; constructor: string | null;
  hito: string | null; hitoFecha: string | null; resumen: string | null;
  enlace: string | null; investigado: boolean; completitud: number;
  cambio: {tipo: RadarChange['type']; detalle: Record<string, unknown>; detectadoAt: string} | null;
  fuente?: 'planeamiento' | 'licencia' | 'anuncio';
  etiquetas?: string[];
  distrito?: string | null;
  /** Tipo de registro (solo en radar_buscar). */
  tipo?: string | null;
  anuncio?: {
    clase: string | null; sede: string | null; expediente: string | null; procedimiento: string | null; categoria: string | null;
    fechaPublicacion: string | null; fechaFin: string | null; retirado: boolean; tituloOriginal: string | null;
  } | null;
  licencia?: {
    tipo: string; direccion: string | null; distrito: string | null; expediente: string | null; procedimiento: string | null;
    tipoExpediente: string | null; fechaSolicitud: string | null; fechaConcesion: string | null; descripcion: string | null; fuente: string;
    /** licencia (ayuntamiento), cedula, certificado o registro (fuentes autonómicas y registros urbanísticos). */
    clase?: 'licencia' | 'cedula' | 'certificado' | 'registro' | null;
  } | null;
};
type SearchResponse = {
  total: number; pagina: number; porPagina: number; filas: Card[];
  etapas: Record<string, number>;
  resumen: {municipios: number; conViviendas: number; conPromotor: number; ubicadas: number};
  puntos: {id: string; titulo: string; lat: number; lng: number; etapa: string | null; tipo?: string | null; exacta: boolean; municipio: string | null; viviendas: number | null}[] | null;
};
type Dato = {
  bloque: string | null; clave: string | null; etiqueta: string | null; valor: string | null; valorNumero: number | null;
  unidad: string | null; fuenteNombre: string | null; fuenteUrl: string | null; fuenteFecha: string | null; extracto: string | null;
  /** Fecha del hecho narrado (homes.radar_fecha_hecho); fuenteFecha es la del documento que lo cuenta. */
  fechaHecho?: string | null;
};
type DetailResponse = {
  tarjeta: Card;
  investigacion: null | {
    resumen: string | null; huecos: string | null; datos: Dato[];
    hallazgos: {titulo: string | null; cuerpo: string | null; fuenteNombre: string | null; fuenteUrl: string | null; fuenteFecha: string | null}[];
  };
  tramites: {fecha: string | null; tramite: string | null; organo: string | null; url: string | null}[];
};

const SORT: Record<RadarSort, string> = {
  date: 'reciente', homes: 'viviendas', buildable: 'superficie', title: 'nombre', completeness: 'completitud',
};
const CLASS_LABEL: Record<string, string> = {operacion: 'Operación', documento: 'Documento', registro: 'Registro de catálogo'};
/** Fichas de homes.radar_licencia según su origen: tipo de ficha y validación. */
const LICENSE_KIND: Record<string, {kind: string; validation: string; typeLabel: string}> = {
  licencia: {kind: 'Licencia de obra', validation: 'Licencia municipal', typeLabel: 'Tipo de licencia'},
  cedula: {kind: 'Primera ocupación', validation: 'Cédulas de habitabilidad', typeLabel: 'Registro'},
  certificado: {kind: 'Edificio terminado', validation: 'Certificado energético oficial', typeLabel: 'Registro'},
  registro: {kind: 'Gestión urbanística', validation: 'Registro urbanístico municipal', typeLabel: 'Tipo de expediente'},
};
function licenseKind(card: Card) {
  return LICENSE_KIND[card.licencia?.clase || 'licencia'] || LICENSE_KIND.licencia;
}

// El radar consulta una vista materializada con búsqueda de texto: algunas
// consultas del archivo completo superan el presupuesto de 4 s del cliente común.
const RADAR_TIMEOUT_MS = 35_000;
let client: SupabaseClient | null | undefined;

function radarClient() {
  if (client !== undefined) return client;
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  // Solo con la clave de servicio: las funciones del radar ya no aceptan la clave pública.
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
  client = url && key ? createClient(url, key, {
    auth: {persistSession: false, autoRefreshToken: false},
    global: {fetch: (input, init) => fetch(input, {...init, signal: init?.signal ? AbortSignal.any([init.signal, AbortSignal.timeout(RADAR_TIMEOUT_MS)]) : AbortSignal.timeout(RADAR_TIMEOUT_MS)})},
  }) : null;
  return client;
}

async function rpc<T>(name: string, args?: Record<string, unknown>): Promise<T> {
  const supabase = radarClient();
  if (!supabase) throw new Error('Supabase no está configurado.');
  const {data, error} = await supabase.rpc(name, args);
  if (error) throw new Error(`${name}: ${error.message}`);
  return data as T;
}

function clean(value: string | null | undefined) {
  return typeof value === 'string' && value.trim() ? value.trim() : null;
}


/** Datos de la licencia como hechos de la ficha (tipo, expediente, fechas, obra). */
function licenseFacts(card: Card): RadarFact[] {
  const lic = card.licencia;
  if (!lic) return [];
  const fact = (label: string, value: string | null | undefined): RadarFact[] => clean(value) ? [{
    label, value: clean(value)!, url: sourceUrl(card.enlace) || '', sourceDate: lic.fechaConcesion || lic.fechaSolicitud,
    sourceName: lic.fuente, excerpt: null, amount: null, unit: null,
  }] : [];
  return [
    ...fact(licenseKind(card).typeLabel, lic.tipoExpediente),
    ...fact('Procedimiento', lic.procedimiento),
    ...fact('Obra', lic.descripcion),
    ...fact(lic.clase === 'cedula' || lic.clase === 'certificado' ? 'Referencia catastral' : 'Expediente', lic.expediente),
    ...fact('Dirección', lic.direccion),
  ];
}

/** Datos del anuncio del tablón (sede, expediente, procedimiento, plazo). */
function noticeFacts(card: Card): RadarFact[] {
  const notice = card.anuncio;
  if (!notice) return [];
  const fact = (label: string, value: string | null | undefined): RadarFact[] => clean(value) ? [{
    label, value: clean(value)!, url: sourceUrl(card.enlace) || '', sourceDate: notice.fechaPublicacion,
    sourceName: notice.sede ? `Sede electrónica ${notice.sede}` : 'Tablón municipal', excerpt: null, amount: null, unit: null,
  }] : [];
  return [
    ...fact('Título en el tablón', notice.tituloOriginal !== card.titulo ? notice.tituloOriginal : null),
    ...fact('Procedimiento', notice.procedimiento),
    ...fact('Categoría', notice.categoria),
    ...fact('Expediente', notice.expediente),
    ...fact('Exposición hasta', notice.fechaFin),
    ...fact('Estado', notice.retirado ? 'Retirado del tablón' : null),
  ];
}

function cardToOpportunity(card: Card): RadarOpportunity {
  const link = sourceUrl(card.enlace);
  const promoter = clean(card.promotor);
  const license = card.fuente === 'licencia';
  const notice = card.fuente === 'anuncio';
  return {
    id: card.id,
    title: card.titulo,
    tags: card.etiquetas || [],
    ...(card.distrito !== undefined ? {districtKey: card.distrito} : {}),
    municipality: card.municipio || 'Sin municipio identificado',
    municipalityKey: card.municipioSlug || undefined,
    province: card.provincia || undefined,
    district: card.licencia?.distrito || null,
    uses: card.usos || [],
    // Lo que no es operación urbanística ni licencia llega sin etapa.
    phase: card.etapa || '',
    ...(card.tipo !== undefined ? {recordType: card.tipo} : {}),
    kind: license ? licenseKind(card).kind : notice ? 'Anuncio municipal' : CLASS_LABEL[card.clase] || 'Expediente',
    intervention: card.instrumento,
    designation: null,
    hypothesis: null,
    lastEvent: card.hitoFecha,
    lastEventLabel: card.hito,
    summary: card.resumen || '',
    gaps: [],
    actors: promoter ? [{
      label: card.promotorRol || 'Promotor', value: promoter, url: link || '',
      sourceDate: null, sourceName: null, excerpt: null, amount: null, unit: null,
    }] : [],
    figures: [],
    useEvidence: notice ? noticeFacts(card) : licenseFacts(card),
    homes: {value: card.viviendas, conflict: false},
    buildable: {value: card.edificabilidadM2, conflict: false},
    point: card.lat !== null && card.lng !== null ? {lat: card.lat, lng: card.lng} : null,
    events: card.hitoFecha && card.hito ? [{
      date: card.hitoFecha, label: card.hito, text: '', url: link || '', basis: 'investigacion', source_date: null,
    }] : [],
    records: [{id: card.id, number: card.id, title: card.titulo, url: link}],
    validation: license ? licenseKind(card).validation : notice ? 'Tablón de anuncios' : card.investigado ? 'Con investigación' : 'Ficha de catálogo',
    operation: card.operacion,
    homesText: card.viviendasTexto,
    surface: card.superficieM2,
    promoter: promoter ? {role: card.promotorRol || 'Promotor', name: promoter} : null,
    builder: clean(card.constructor),
    precise: card.ubicacionExacta,
    completeness: card.completitud,
    link,
    change: card.cambio ? {type: card.cambio.tipo, detail: card.cambio.detalle || {}, detectedAt: card.cambio.detectadoAt} : null,
  };
}

function datoToFact(dato: Dato): RadarFact {
  return {
    label: clean(dato.etiqueta) || clean(dato.clave) || 'Dato documentado',
    value: clean(dato.valor) || '',
    url: sourceUrl(dato.fuenteUrl) || '',
    sourceDate: dato.fuenteFecha,
    sourceName: clean(dato.fuenteNombre),
    excerpt: clean(dato.extracto),
    amount: dato.valorNumero,
    unit: clean(dato.unidad),
  };
}

function stepsToEvents(detail: DetailResponse) {
  return (detail.tramites || []).filter(step => step.fecha).map(step => ({
    date: step.fecha!, label: clean(step.tramite) || 'Trámite', text: clean(step.organo) || '',
    url: sourceUrl(step.url) || '', basis: 'tramite_estructurado', source_date: null,
  }));
}

function detailToOpportunity(detail: DetailResponse): RadarOpportunity {
  const base = cardToOpportunity(detail.tarjeta);
  const research = detail.investigacion;
  if (!research) {
    // Licencias y fichas sin investigación: la cronología son sus trámites.
    const steps = stepsToEvents(detail).sort((a, b) => b.date.localeCompare(a.date));
    return steps.length ? {...base, events: steps} : base;
  }
  const datos = research.datos || [];
  const block = (name: string) => datos.filter(dato => dato.bloque === name).map(datoToFact);
  const findings: RadarFact[] = (research.hallazgos || []).map(finding => ({
    label: clean(finding.titulo) || 'Hallazgo', value: clean(finding.cuerpo) || '', url: sourceUrl(finding.fuenteUrl) || '',
    sourceDate: finding.fuenteFecha, sourceName: clean(finding.fuenteNombre), excerpt: null, amount: null, unit: null,
  }));
  // La cronología se fecha por el hecho, no por el documento que lo cita: un acta de 2026 que repasa
  // un decreto de 2020 no es un hito de 2026. La fecha del documento solo se enseña si es distinta.
  const chronology = datos.filter(dato => dato.bloque === 'cronologia');
  const eventDate = (dato: Dato) => dato.fechaHecho === undefined ? dato.fuenteFecha : dato.fechaHecho;
  const events = [
    ...chronology.filter(dato => eventDate(dato)).map(dato => ({
      date: eventDate(dato)!, label: clean(dato.etiqueta) || 'Hito', text: clean(dato.valor) || '',
      url: sourceUrl(dato.fuenteUrl) || '', basis: 'investigacion',
      source_date: dato.fuenteFecha && dato.fuenteFecha !== eventDate(dato) ? dato.fuenteFecha : null,
    })),
    ...stepsToEvents(detail),
  ].sort((a, b) => b.date.localeCompare(a.date));
  // Antecedentes citados sin fecha legible: se quedan como hechos documentados, no en la línea de tiempo.
  const undated = chronology.filter(dato => !eventDate(dato) && dato.fuenteFecha).map(datoToFact);
  return {
    ...base,
    summary: clean(research.resumen) || base.summary,
    gaps: clean(research.huecos) ? [research.huecos!.trim()] : [],
    actors: block('actores').length ? block('actores') : base.actors,
    figures: [...block('cifras'), ...datos.filter(d => d.bloque === 'programa' && d.valorNumero !== null && d.unidad).map(datoToFact)],
    useEvidence: [...block('situacion'), ...undated, ...datos.filter(d => d.bloque === 'programa' && !(d.valorNumero !== null && d.unidad)).map(datoToFact), ...findings, ...block('prensa')],
    events: events.length ? events : base.events,
  };
}

function toQuery(filters: RadarFilters, extra: Record<string, unknown>) {
  return {
    alcance: filters.alcance,
    q: filters.query,
    provincia: filters.province,
    municipio: filters.municipality,
    etapa: filters.phase,
    uso: filters.use,
    instrumento: filters.intervention,
    desde: filters.from,
    hasta: filters.to,
    minViviendas: filters.minHomes,
    minSuperficie: filters.minBuildable,
    tipos: filters.recordTypes ? filters.recordTypes.split(',') : undefined,
    hace: filters.work,
    vivienda: filters.housing,
    quien: filters.promoterKind,
    senal: filters.signal,
    conPromotor: filters.withActor,
    conUbicacion: filters.mapped,
    ...extra,
  };
}

// Las opciones solo cambian con el refresco (cada 3 h): se guardan 15 min en
// memoria para no repetir la consulta y aguantar mientras refresca la vista.
let optionsCache: {at: number; value: Promise<RadarCatalogInfo>} | null = null;
const OPTIONS_TTL_MS = 15 * 60_000;

export function radarOptions(): Promise<RadarCatalogInfo> {
  if (optionsCache && Date.now() - optionsCache.at < OPTIONS_TTL_MS) return optionsCache.value;
  const value = loadOptions();
  const entry = {at: Date.now(), value};
  optionsCache = entry;
  value.catch(() => {if (optionsCache === entry) optionsCache = null;});
  return value;
}

async function loadOptions(): Promise<RadarCatalogInfo> {
  const data = await rpc<{
    actualizado: string | null; total: number; novedades: number;
    provincias: {nombre: string; total: number; novedades: number}[];
    municipios: {slug: string; nombre: string; provincia: string | null; total: number; novedades: number}[];
    usos: string[]; instrumentos: string[];
    etiquetas?: Record<string, {total: number; novedades: number}>;
    distritos?: {slug: string; nombre: string; total: number; novedades: number}[];
  }>('radar_opciones');
  // Total de licencias para la cabecera; si falla, la cabecera sale sin esa cifra.
  const licenses = await rpc<number>('radar_licencias_total').catch(() => null);
  return {
    updatedAt: data.actualizado,
    total: data.total,
    recent: data.novedades,
    licenses: typeof licenses === 'number' ? licenses : null,
    provinces: data.provincias.map(p => ({name: p.nombre, total: p.total, recent: p.novedades})),
    municipalities: data.municipios.map(m => ({slug: m.slug, name: m.nombre, province: m.provincia || '', total: m.total, recent: m.novedades})),
    uses: data.usos,
    instruments: data.instrumentos,
    districts: (data.distritos || []).map(d => ({slug: d.slug, name: d.nombre, total: d.total, recent: d.novedades})),
    tags: Object.fromEntries(Object.entries(data.etiquetas || {}).map(([tag, n]) => [tag, {total: n.total, recent: n.novedades}])),
  };
}

/** Restricciones del plan que se suman a la consulta (zona contratada). */
export type RadarAccessQuery = Record<string, unknown>;

/** Ids que encajan con unos filtros (avisos): sin tarjetas ni recuentos. */
export async function radarMatchingIds(filters: RadarFilters, access: RadarAccessQuery): Promise<string[]> {
  const data = await rpc<{ids: string[]}>('radar_buscar', {p: toQuery(filters, {...access, soloIds: true})});
  return data.ids || [];
}

function nearQuery(near: RadarNear | null | undefined) {
  return near ? {cerca: {lat: near.lat, lng: near.lng, radio: near.radius}, orden: 'distancia'} : {};
}

export async function radarSearch(filters: RadarFilters, sort: RadarSort, page: number, map: boolean, followed: string[], access: RadarAccessQuery = {}, near: RadarNear | null = null): Promise<RadarSearchPage> {
  const data = await rpc<SearchResponse>('radar_buscar', {
    p: toQuery(filters, {orden: SORT[sort], pagina: page, porPagina: 25, mapa: map, ...(filters.followed ? {ids: followed} : {}), ...access, ...nearQuery(near)}),
  });
  const points: RadarPoint[] = (data.puntos || []).map(point => ({
    id: point.id, title: point.titulo, lat: point.lat, lng: point.lng, phase: point.etapa || '', recordType: point.tipo ?? null,
    precise: point.exacta, municipality: point.municipio || '', homes: point.viviendas,
  }));
  return {
    rows: data.filas.map(cardToOpportunity),
    points,
    count: data.total,
    page: data.pagina,
    pageSize: data.porPagina,
    phaseCounts: data.etapas,
    summary: {
      municipalities: data.resumen.municipios, withHomes: data.resumen.conViviendas,
      withPromoter: data.resumen.conPromotor, located: data.resumen.ubicadas,
    },
  };
}

export async function radarRecords(ids: string[]): Promise<RadarOpportunity[]> {
  if (!ids.length) return [];
  const data = await rpc<SearchResponse>('radar_buscar', {p: {ids, alcance: 'archivo', porPagina: ids.length}});
  return data.filas.map(cardToOpportunity);
}

export async function radarDetail(id: string): Promise<RadarOpportunity | null> {
  // radar_detalle no trae el tipo: se lee del índice (una fila por clave primaria).
  const [data, card] = await Promise.all([
    rpc<DetailResponse | null>('radar_detalle', {p_id: id}),
    radarRecords([id]).then(rows => rows[0] || null).catch(() => null),
  ]);
  if (!data?.tarjeta) return null;
  const detail = detailToOpportunity(data);
  return card?.recordType ? {...detail, recordType: card.recordType, phase: card.phase, intervention: card.intervention} : detail;
}

/** Cada fila exportada lee sus textos del origen: 1.000 filas tardan unos 9 s. */
export const RADAR_EXPORT_LIMIT = 1000;

export async function radarExport(filters: RadarFilters, sort: RadarSort, followed: string[], access: RadarAccessQuery = {}, limit = RADAR_EXPORT_LIMIT): Promise<RadarOpportunity[]> {
  const data = await rpc<SearchResponse>('radar_buscar', {
    p: toQuery(filters, {orden: SORT[sort], pagina: 1, porPagina: Math.min(limit, RADAR_EXPORT_LIMIT), ...(filters.followed ? {ids: followed} : {}), ...access}),
  });
  return data.filas.map(cardToOpportunity);
}

/**
 * Versión de escaparate de una ficha (sin plan de pago): se ve qué es, dónde
 * y en qué etapa está, pero no cifras, promotor, resumen completo ni fuentes.
 */
export function redactOpportunity(o: RadarOpportunity): RadarOpportunity {
  return {
    ...o,
    summary: o.summary ? `${o.summary.slice(0, 150).replace(/\s+\S*$/, '')}…` : '',
    gaps: [], actors: [], figures: [], useEvidence: [],
    homes: {value: null, conflict: false}, buildable: {value: null, conflict: false},
    homesText: null, surface: null, promoter: null, builder: null, link: null,
    events: o.events.slice(0, 1).map(event => ({...event, url: '', text: ''})),
    records: o.records.map(record => ({...record, url: null})),
    // El tipo de cambio se ve; el dato nuevo (viviendas, superficie…) no.
    change: o.change ? {...o.change, detail: {}} : o.change,
    locked: true,
  };
}

type LicenseRow = {
  id: string; titulo: string; tipo: string | null; uso: string | null; procedimiento: string | null; direccion: string | null;
  distrito: string | null; municipio: string | null; municipioSlug: string | null; provincia: string | null; fecha: string | null;
  lat: number | null; lng: number | null; titular: string | null; proyectoId: string | null;
};
type LicenseResponse = {
  total: number; masDe: boolean; pagina: number; porPagina: number; filas: LicenseRow[];
  puntos: {id: string; titulo: string; lat: number; lng: number; tipo: string | null; fecha: string | null}[] | null;
};

/** Títulos de licencias en mayúsculas («INFORMACIÓN PÚBLICA…») pasan a frase normal. */
function sentenceCase(value: string) {
  const letters = value.replace(/[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]/g, '');
  if (!letters || letters !== letters.toUpperCase()) return value;
  const lower = value.toLowerCase();
  return lower.charAt(0).toUpperCase() + lower.slice(1);
}

const MINUSCULAS = new Set(['de', 'del', 'la', 'las', 'el', 'los', 'y', 'e', 'a', 'en']);

/** «PASEO CASTELLANA 214» → «Paseo Castellana 214» (solo si viene todo en mayúsculas). */
function titleCase(value: string | null) {
  if (!value) return value;
  const letters = value.replace(/[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]/g, '');
  if (!letters || letters !== letters.toUpperCase()) return value;
  return value.toLowerCase().split(/(\s+)/).map((word, index) =>
    index > 0 && MINUSCULAS.has(word) ? word : word.charAt(0).toUpperCase() + word.slice(1)).join('');
}

/**
 * Todas las licencias que encajan con la búsqueda: texto, zona del plan o
 * cercanía. Las que ya son operaciones del radar no se repiten aquí.
 */
export async function radarLicenses(filters: RadarFilters, page: number, map: boolean, access: RadarAccessQuery = {}, near: RadarNear | null = null): Promise<RadarLicensePage> {
  const data = await rpc<LicenseResponse>('radar_licencias', {
    p: {
      q: filters.query, provincia: filters.province, municipio: filters.municipality, desde: filters.from, hasta: filters.to,
      pagina: page, porPagina: 25, mapa: map, ...access, ...nearQuery(near),
    },
  });
  return {
    count: data.total,
    more: data.masDe,
    page: data.pagina,
    pageSize: data.porPagina,
    rows: (data.filas || []).map(row => ({
      id: row.id, title: sentenceCase(clean(row.titulo) || 'Licencia'), type: clean(row.tipo), use: clean(row.uso),
      procedure: clean(row.procedimiento), address: titleCase(clean(row.direccion)), district: titleCase(clean(row.distrito)),
      municipality: clean(row.municipio), municipalityKey: row.municipioSlug, province: clean(row.provincia),
      date: row.fecha, lat: row.lat, lng: row.lng, holder: clean(row.titular), projectId: row.proyectoId,
    })),
    points: (data.puntos || []).map(point => ({id: point.id, title: sentenceCase(clean(point.titulo) || 'Licencia'), lat: point.lat, lng: point.lng, type: clean(point.tipo), date: point.fecha})),
  };
}
