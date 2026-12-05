import type {RadarScope} from '@/lib/radar';

/** Planes del radar. Fuente única para servidor (límites) e interfaz (precios). */
export const RADAR_PLAN_IDS = ['gratis', 'profesional', 'equipo'] as const;
export type RadarPlanId = typeof RADAR_PLAN_IDS[number];
export const RADAR_PAID_PLANS = ['profesional', 'equipo'] as const satisfies readonly RadarPlanId[];
export type RadarPaidPlanId = typeof RADAR_PAID_PLANS[number];

/** Facturación: mensual o anual (el anual sale con dos meses gratis). */
export const BILLING_INTERVALS = ['mensual', 'anual'] as const;
export type BillingInterval = typeof BILLING_INTERVALS[number];

/** Precio sin IVA de un plan en un periodo de facturación. */
export function planPrice(plan: RadarPlan, interval: BillingInterval) {
  return interval === 'anual' ? plan.annualPrice : plan.price;
}

export const ALERT_FREQUENCIES = ['nunca', 'semanal', 'diaria', 'inmediata'] as const;
export type AlertFrequency = typeof ALERT_FREQUENCIES[number];

/** Zona elegida: provincia, municipio o (en Madrid capital) distrito, que cuenta como un municipio. */
export type RadarZone = {type: 'provincia' | 'municipio' | 'distrito'; value: string};
/** Municipio que se elige por distritos (es como 60 municipios juntos). */
export const MUNICIPIO_POR_DISTRITOS = 'madrid';

/** La zona cuenta para el plan: en planes por municipio, los distritos de Madrid cuentan como municipios. */
export function zoneFits(plan: RadarPlan, zone: RadarZone) {
  if (plan.zone.type === 'municipio') {
    return zone.type === 'distrito' || (zone.type === 'municipio' && zone.value !== MUNICIPIO_POR_DISTRITOS);
  }
  return zone.type === plan.zone.type;
}

/** Parámetros de zona para radar_buscar. */
export function zoneParams(zones: RadarZone[]): Record<string, string[]> {
  const of = (type: RadarZone['type']) => zones.filter(zone => zone.type === type).map(zone => zone.value);
  return Object.fromEntries(Object.entries({zonaProvincias: of('provincia'), zonaMunicipios: of('municipio'), zonaDistritos: of('distrito')})
    .filter(([, values]) => values.length));
}

export type RadarPlan = {
  id: RadarPlanId;
  name: string;
  /** Euros al mes, IVA no incluido. */
  price: number;
  /** Euros al año, IVA no incluido (pago anual: 10 meses por 12). */
  annualPrice: number;
  audience: string;
  /** Qué zona puede elegir: municipios o provincias, y cuántas. `nacional` no restringe. */
  zone: {type: 'municipio' | 'provincia' | 'nacional'; max: number};
  scopes: RadarScope[];
  /** Ficha completa (cifras, promotor, fuentes) o tarjeta resumida. */
  fullCards: boolean;
  alerts: AlertFrequency[];
  maxSearches: number;
  maxPortfolio: number;
  exportRows: number;
  compare: boolean;
  /** Filtros de contenido, tamaño, fechas y promotor (el plan gratis usa los básicos). */
  advancedFilters: boolean;
  /** Avisos de búsquedas guardadas (alertas por zona); sin esto, solo de la cartera. */
  searchAlerts: boolean;
  /** Personas que pueden usar la cuenta. */
  users: number;
  features: string[];
};

export const RADAR_PLANS: Record<RadarPlanId, RadarPlan> = {
  gratis: {
    id: 'gratis', name: 'Gratis', price: 0, annualPrice: 0, audience: 'Para conocer Homes y consultar proyectos concretos.',
    zone: {type: 'nacional', max: 0}, scopes: ['novedades', 'operaciones'], fullCards: false,
    alerts: ['nunca', 'semanal'], maxSearches: 1, maxPortfolio: 3, exportRows: 0, compare: false,
    advancedFilters: false, searchAlerts: false, users: 1,
    features: [
      'Resumen, fase y mapa de todos los proyectos',
      'Cronología completa y enlace a la fuente oficial de cada dato',
      'Titulares de las noticias de prensa de cada proyecto',
      '3 fichas completas al mes, con cifras, promotor, prensa, análisis y documentos',
      'Sigue hasta 3 proyectos y recibe cada semana un resumen de sus cambios',
      'Radar de toda España con tarjetas resumidas y filtros básicos',
    ],
  },
  profesional: {
    id: 'profesional', name: 'Profesional', price: 39, annualPrice: 390, audience: 'Para arquitectos, consultores, agentes y promotoras que trabajan una zona.',
    zone: {type: 'municipio', max: 5}, scopes: ['novedades', 'operaciones', 'archivo'], fullCards: true,
    alerts: ['nunca', 'semanal', 'diaria'], maxSearches: 20, maxPortfolio: 5000, exportRows: 1000, compare: true,
    advancedFilters: true, searchAlerts: true, users: 1,
    features: [
      'Todas las fichas completas, sin límite',
      'Cifras de cada proyecto: viviendas, superficies y edificabilidad, cuando constan en las fuentes',
      'Quién está detrás: promotor y demás actores documentados',
      'Qué falta por confirmar y notas de análisis de cada proyecto',
      'Noticias de prensa completas, con enlace a la publicación original',
      'Documentos oficiales del expediente (memorias, informes, anexos) a un clic',
      'Avisos diarios de novedades en hasta 5 municipios (en Madrid capital, distritos)',
      'Sigue todos los proyectos que quieras, con aviso diario de sus cambios',
      'Todos los filtros del radar (promotor, viviendas, superficie, fase…), comparador y exportación a CSV de hasta 1.000 filas',
    ],
  },
  equipo: {
    id: 'equipo', name: 'Equipo', price: 149, annualPrice: 1490, audience: 'Para promotoras, constructoras y proveedores con equipo comercial.',
    zone: {type: 'nacional', max: 0}, scopes: ['novedades', 'operaciones', 'archivo'], fullCards: true,
    alerts: ['nunca', 'semanal', 'diaria'], maxSearches: 200, maxPortfolio: 5000, exportRows: 5000, compare: true,
    advancedFilters: true, searchAlerts: true, users: 5,
    features: [
      'Toda España, sin elegir zonas: avisos diarios de novedades en cualquier municipio',
      'Hasta 5 personas con una sola suscripción',
      'Todas las fichas completas, sin límite',
      'Cifras de cada proyecto: viviendas, superficies y edificabilidad, cuando constan en las fuentes',
      'Quién está detrás: promotor y demás actores documentados',
      'Qué falta por confirmar y notas de análisis de cada proyecto',
      'Noticias de prensa completas, con enlace a la publicación original',
      'Documentos oficiales del expediente (memorias, informes, anexos) a un clic',
      'Sigue todos los proyectos que quieras, con aviso diario de sus cambios',
      'Hasta 200 búsquedas guardadas, cada una con su aviso',
      'Todos los filtros del radar (promotor, viviendas, superficie, fase…), comparador y exportación a CSV de hasta 5.000 filas',
    ],
  },
};

/**
 * Periodo de pruebas: toda cuenta con sesión tiene el plan más completo, pague
 * o no. Para empezar a cobrar, `NEXT_PUBLIC_RADAR_ABIERTO=0` (o cambiar aquí).
 */
export const OPEN_ACCESS = process.env.NEXT_PUBLIC_RADAR_ABIERTO !== '0';
export const OPEN_ACCESS_PLAN: RadarPlanId = 'equipo';

export function radarPlan(id: string | null | undefined): RadarPlan {
  return RADAR_PLANS[(RADAR_PLAN_IDS as readonly string[]).includes(id || '') ? id as RadarPlanId : 'gratis'];
}

export function isPaidPlan(id: string): id is RadarPaidPlanId {
  return (RADAR_PAID_PLANS as readonly string[]).includes(id);
}

export const ALERT_LABEL: Record<AlertFrequency, string> = {
  nunca: 'Sin avisos', semanal: 'Resumen semanal', diaria: 'Resumen diario', inmediata: 'En cada actualización',
};

/**
 * Frecuencia que se aplica de verdad: si el plan ya no permite la elegida
 * (bajó de plan o caducó), la más frecuente que sí permite sin pasarse.
 */
export function effectiveFrequency(plan: RadarPlan, chosen: string | null | undefined): AlertFrequency {
  const wanted = Math.max(0, ALERT_FREQUENCIES.indexOf((chosen || 'nunca') as AlertFrequency));
  return [...plan.alerts].filter(f => ALERT_FREQUENCIES.indexOf(f) <= wanted)
    .sort((a, b) => ALERT_FREQUENCIES.indexOf(b) - ALERT_FREQUENCIES.indexOf(a))[0] || 'nunca';
}
