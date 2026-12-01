import {RADAR_PLANS, type RadarPlanId} from '@/lib/radar-plans';

/**
 * Niveles de la plataforma = planes de la cuenta (lib/radar-plans.ts). Aquí
 * solo se traducen a los límites de las vistas generales (tablas, estadísticas).
 */
export type TierId = RadarPlanId;

export const TIER_LABEL: Record<TierId, string> = Object.fromEntries(
  Object.values(RADAR_PLANS).map(plan => [plan.id, plan.name]),
) as Record<TierId, string>;

export type TierLimits = {
  maxTableRows: number;
  exportFilteredCsv: boolean;
  /** Si no es null, la ficha trunca el resumen a esta longitud */
  resumenPreviewChars: number | null;
  /** Cuántas filas del ranking de municipios se muestran en /estadisticas */
  statsMunicipioRowsVisible: number | null;
  statsTipoRowsVisible: number | null;
};

export function getTierLimits(tier: TierId): TierLimits {
  switch (tier) {
    case 'gratis':
      return {maxTableRows: 60, exportFilteredCsv: false, resumenPreviewChars: 400, statsMunicipioRowsVisible: 10, statsTipoRowsVisible: 8};
    case 'profesional':
    case 'equipo':
      return {maxTableRows: 20_000, exportFilteredCsv: true, resumenPreviewChars: null, statsMunicipioRowsVisible: null, statsTipoRowsVisible: null};
  }
}
