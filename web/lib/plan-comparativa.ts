import {FICHA_DESBLOQUEOS_MES} from '@/lib/ficha-acceso';
import {ALERT_LABEL, RADAR_PLAN_IDS, RADAR_PLANS, type RadarPlan, type RadarPlanId} from '@/lib/radar-plans';

/** Valor de una celda: incluido, no incluido o un texto con el límite. */
export type Celda = boolean | string;

export type FilaComparativa = {etiqueta: string; detalle?: string; valores: Record<RadarPlanId, Celda>};
export type GrupoComparativa = {titulo: string; filas: FilaComparativa[]};

const n = (value: number) => new Intl.NumberFormat('es-ES', {useGrouping: 'always'}).format(value);

function porPlan(fn: (plan: RadarPlan) => Celda): Record<RadarPlanId, Celda> {
  return Object.fromEntries(RADAR_PLAN_IDS.map(id => [id, fn(RADAR_PLANS[id])])) as Record<RadarPlanId, Celda>;
}

const fichaCompleta = (plan: RadarPlan): Celda => plan.fullCards ? true : `${FICHA_DESBLOQUEOS_MES} fichas al mes`;

/** Todos los planes ven toda España; cambia dónde las tarjetas salen completas. */
function territorio(plan: RadarPlan): string {
  if (!plan.fullCards) return 'Toda España, tarjetas resumidas';
  if (plan.zone.type === 'municipio') return `Toda España; completas en tus ${plan.zone.max} municipios`;
  if (plan.zone.type === 'provincia') return `Toda España; completas en tus ${plan.zone.max} provincias`;
  return 'Toda España, tarjetas completas';
}

function avisosZona(plan: RadarPlan): Celda {
  if (!plan.searchAlerts) return false;
  const frecuencia = plan.alerts.includes('diaria') ? 'Diarios' : 'Semanales';
  return plan.zone.type === 'nacional' ? `${frecuencia}, toda España` : `${frecuencia}, en tu zona`;
}

function resumenSeguidos(plan: RadarPlan): string {
  const mejor = [...plan.alerts].reverse().find(f => f !== 'nunca');
  return mejor ? ALERT_LABEL[mejor].replace('Resumen ', '').replace(/^./, c => c.toUpperCase()) : 'Sin avisos';
}

/**
 * Comparativa de planes, sacada de los límites reales de cada plan
 * (lib/radar-plans.ts) para que la página nunca prometa otra cosa.
 */
export function comparativaPlanes(): GrupoComparativa[] {
  return [
    {
      titulo: 'Fichas de proyecto',
      filas: [
        {etiqueta: 'Resumen, fase y mapa del ámbito', detalle: 'También sin cuenta', valores: porPlan(() => true)},
        {etiqueta: 'Cronología completa y fuentes oficiales', valores: porPlan(() => true)},
        {etiqueta: 'Noticias de prensa', detalle: 'Qué cuenta cada medio, con enlace al original', valores: porPlan(plan => plan.fullCards ? true : `Titulares; completas en ${FICHA_DESBLOQUEOS_MES} fichas al mes`)},
        {etiqueta: 'Cifras', detalle: 'Viviendas, superficies y edificabilidad', valores: porPlan(fichaCompleta)},
        {etiqueta: 'Quién está detrás', detalle: 'Promotor y demás actores documentados', valores: porPlan(fichaCompleta)},
        {etiqueta: 'Qué falta por confirmar y análisis', valores: porPlan(fichaCompleta)},
        {etiqueta: 'Documentos oficiales', detalle: 'Memorias, informes y anexos del expediente', valores: porPlan(plan => plan.fullCards ? true : `Ves la lista; se abren en ${FICHA_DESBLOQUEOS_MES} fichas al mes`)},
      ],
    },
    {
      titulo: 'Avisos',
      filas: [
        {etiqueta: 'Proyectos que puedes seguir', valores: porPlan(plan => plan.maxPortfolio >= 1000 ? 'Sin límite' : n(plan.maxPortfolio))},
        {etiqueta: 'Cambios de los proyectos que sigues', valores: porPlan(resumenSeguidos)},
        {etiqueta: 'Novedades de tu zona', detalle: 'Proyectos nuevos y cambios de fase', valores: porPlan(avisosZona)},
      ],
    },
    {
      titulo: 'Radar',
      filas: [
        {etiqueta: 'Territorio', detalle: 'Dónde ves tarjetas completas', valores: porPlan(territorio)},
        {etiqueta: 'Filtros', valores: porPlan(plan => plan.advancedFilters ? 'Todos: promotor, viviendas, superficie, fase…' : 'Básicos: uso e instrumento')},
        {etiqueta: 'Búsquedas guardadas', valores: porPlan(plan => n(plan.maxSearches))},
        {etiqueta: 'Comparador de proyectos', valores: porPlan(plan => plan.compare)},
        {etiqueta: 'Exportar a CSV', valores: porPlan(plan => plan.exportRows ? `Hasta ${n(plan.exportRows)} filas` : false)},
      ],
    },
    {
      titulo: 'Cuenta',
      filas: [
        {etiqueta: 'Personas', valores: porPlan(plan => plan.users === 1 ? '1' : `Hasta ${plan.users}`)},
        {etiqueta: 'Prueba gratis', valores: porPlan(plan => plan.price ? '14 días' : false)},
      ],
    },
  ];
}
