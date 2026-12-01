import 'server-only';

import {cookies} from 'next/headers';
import {ADMIN_COOKIE, isValidAdminSession} from '@/lib/admin-auth';
import {adminRpc} from '@/lib/radar-server/admin';
import {effectivePlan, type RadarAccount, type RadarTeamOwner} from '@/lib/radar-server/account';
import type {RadarPlanId} from '@/lib/radar-plans';

/** Segunda comprobación (además del middleware): sesión de administrador. */
export async function isAdmin() {
  return isValidAdminSession((await cookies()).get(ADMIN_COOKIE)?.value);
}

export type AdminRadarAccount = {
  userId: string;
  email: string;
  plan: RadarPlanId;
  estado: RadarAccount['estado'];
  periodoFin: string | null;
  stripeCliente: boolean;
  suscripcion: boolean;
  creadoAt: string;
  ultimoAcceso: string | null;
  avisoFrecuencia: string;
  ultimoEnvioAt: string | null;
  busquedas: number;
  cartera: number;
  equipo: RadarTeamOwner | null;
  miembros: {email: string; joined: boolean}[];
  /** Plan que se aplica de verdad (acceso abierto, equipo, caducidad). */
  planEfectivo: RadarPlanId;
  cortesia: boolean;
};

export type AdminRadarMetrics = {
  cuentas: {
    total: number; ultimos30: number; checkout: number; suscritas: number; prueba: number; pago: number;
    impago: number; canceladas: number; cortesia: number; conAvisos: number;
    porPlan: Record<RadarPlanId, number>;
  };
  busquedas: {total: number; conAviso: number};
  cartera: number;
  equipos: {titulares: number; unidos: number; pendientes: number};
  envios30: {correos: number; fallidos: number; avisos: number};
};

export async function loadAdminRadar() {
  const [cuentas, metricas] = await Promise.all([
    adminRpc<Omit<AdminRadarAccount, 'planEfectivo' | 'cortesia'>[]>('radar_admin_cuentas'),
    adminRpc<AdminRadarMetrics>('radar_admin_metricas'),
  ]);
  return {
    metricas,
    cuentas: cuentas.map(c => ({
      ...c,
      planEfectivo: effectivePlan(c).id,
      cortesia: c.plan !== 'gratis' && c.estado === 'activa' && !c.suscripcion,
    })),
  };
}
