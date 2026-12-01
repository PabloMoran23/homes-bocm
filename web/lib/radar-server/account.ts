import 'server-only';
import {currentUser} from '@/lib/auth/server';

import {createClient} from '@supabase/supabase-js';
import {accountsConfigured, adminRpc} from '@/lib/radar-server/admin';
import {ALERT_FREQUENCIES, OPEN_ACCESS, OPEN_ACCESS_PLAN, radarPlan, zoneFits, zoneParams, type AlertFrequency, type RadarPlan, type RadarPlanId, type RadarZone} from '@/lib/radar-plans';
import type {RadarScope} from '@/lib/radar';

export type RadarAccount = {
  userId: string;
  email: string;
  plan: RadarPlanId;
  estado: 'activa' | 'prueba' | 'impago' | 'cancelada';
  periodoFin: string | null;
  stripeCustomerId: string | null;
  stripeSubscriptionId: string | null;
  zonas: RadarZone[];
  avisoFrecuencia: AlertFrequency;
  ultimoEnvioAt: string | null;
  bajaToken: string;
  avisosSinLeer: number;
  /** Equipo al que pertenece (plan del titular), si alguien le ha invitado. */
  equipo: RadarTeamOwner | null;
};

export type RadarTeamOwner = {titularEmail: string; plan: RadarPlanId; estado: RadarAccount['estado']; periodoFin: string | null};
type PlanSource = {plan: string; estado: RadarAccount['estado']; periodoFin: string | null};

/** Plan de una suscripción: un plan impagado o cancelado se mantiene hasta fin de periodo. */
export function subscriptionPlan(source: PlanSource): RadarPlan {
  const expired = source.periodoFin ? new Date(source.periodoFin).getTime() < Date.now() : true;
  if ((source.estado === 'cancelada' || source.estado === 'impago') && expired) return radarPlan('gratis');
  return radarPlan(source.plan);
}

/** Quién consulta: anónimo o una cuenta, con el plan que tiene en vigor. */
export type RadarViewer = {
  user: {id: string; email: string} | null;
  account: RadarAccount | null;
  plan: RadarPlan;
};

const ANON: RadarViewer = {user: null, account: null, plan: radarPlan('gratis')};

/**
 * Plan efectivo: el suyo o, si es miembro de un equipo, el del titular cuando
 * ese plan admite varios usuarios y es mejor que el propio.
 */
export function effectivePlan(account: (PlanSource & {equipo?: RadarTeamOwner | null}) | null): RadarPlan {
  if (!account) return radarPlan('gratis');
  if (OPEN_ACCESS) return radarPlan(OPEN_ACCESS_PLAN);
  const own = subscriptionPlan(account);
  const team = account.equipo ? subscriptionPlan(account.equipo) : null;
  return team && team.users > 1 && team.price > own.price ? team : own;
}

async function userFromToken(token: string) {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !key) return null;
  const client = createClient(url, key, {auth: {persistSession: false, autoRefreshToken: false}});
  const {data, error} = await client.auth.getUser(token);
  return error || !data.user?.email ? null : {id: data.user.id, email: data.user.email};
}

export async function loadAccount(user: {id: string; email: string}) {
  return adminRpc<RadarAccount>('radar_cuenta', {p_user: user.id, p_email: user.email});
}

/**
 * Usuario de la petición: sesión de la plataforma (cookies) y, para clientes
 * que no usan cookies, `Authorization: Bearer <token>`. Carga su cuenta.
 */
export async function getViewer(request: Request): Promise<RadarViewer> {
  if (!accountsConfigured()) return ANON;
  let user = await currentUser().catch(() => null);
  if (!user) {
    const header = request.headers.get('authorization') || '';
    const token = header.startsWith('Bearer ') ? header.slice(7) : '';
    if (token) user = await userFromToken(token);
  }
  if (!user) return ANON;
  const account = await loadAccount(user);
  return {user, account, plan: effectivePlan(account)};
}

/** Zonas válidas para el plan, recortadas al máximo permitido. */
export function zonesForPlan(plan: RadarPlan, zones: RadarZone[]) {
  if (plan.zone.type === 'nacional') return [];
  return zones.filter(zone => zoneFits(plan, zone)).slice(0, plan.zone.max);
}

/**
 * Restricción de zona para radar_buscar. null = sin restricción (Empresa o
 * escaparate anónimo); objeto vacío de zonas = cuenta sin zona elegida.
 */
export function zoneQuery(viewer: RadarViewer): Record<string, string[]> | null {
  if (!viewer.account || viewer.plan.zone.type === 'nacional') return null;
  const zones = zonesForPlan(viewer.plan, viewer.account.zonas);
  if (!zones.length) return null;
  return zoneParams(zones);
}

export function allowedScope(viewer: RadarViewer, scope: RadarScope): RadarScope {
  return viewer.plan.scopes.includes(scope) ? scope : viewer.plan.scopes[0];
}

/** Plan por zona sin ninguna zona válida elegida: no ve nada completo ni recibe avisos de búsquedas. */
export function missingZone(viewer: RadarViewer) {
  return Boolean(viewer.account) && viewer.plan.zone.type !== 'nacional' && !zonesForPlan(viewer.plan, viewer.account!.zonas).length;
}

/** El escaparate (sin cuenta o sin zona) solo ve la primera página. */
export function isShowcase(viewer: RadarViewer) {
  return !viewer.account || (viewer.plan.zone.type !== 'nacional' && !zonesForPlan(viewer.plan, viewer.account.zonas).length);
}

export function validFrequency(plan: RadarPlan, value: unknown): AlertFrequency | null {
  return typeof value === 'string' && (ALERT_FREQUENCIES as readonly string[]).includes(value) && plan.alerts.includes(value as AlertFrequency)
    ? value as AlertFrequency : null;
}

export function validZones(plan: RadarPlan, value: unknown): RadarZone[] | null {
  if (!Array.isArray(value) || value.length > 60) return null;
  const zones = value.filter((zone): zone is RadarZone => Boolean(zone) && typeof zone === 'object'
    && (zone.type === 'provincia' || zone.type === 'municipio' || zone.type === 'distrito') && typeof zone.value === 'string'
    && zone.value.length > 0 && zone.value.length <= 120);
  if (zones.length !== value.length) return null;
  if (plan.zone.type === 'nacional') return zones;
  // Se guardan también las de otro tipo (se conservan al cambiar de plan); solo cuentan las del plan.
  if (zones.filter(zone => zoneFits(plan, zone)).length > plan.zone.max) return null;
  return zones;
}
