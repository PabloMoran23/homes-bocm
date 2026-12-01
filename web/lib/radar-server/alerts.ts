import 'server-only';

import {adminRpc} from '@/lib/radar-server/admin';
import {effectivePlan, zonesForPlan, type RadarAccount, type RadarTeamOwner} from '@/lib/radar-server/account';
import {zoneParams} from '@/lib/radar-plans';
import {digestMail, type DigestItem} from '@/lib/radar-server/emails';
import {sendRadarMail} from '@/lib/radar-server/mail';
import {radarRecords, radarSearch} from '@/lib/radar-live';
import {readFilters} from '@/lib/radar';
import {ALERT_LABEL, effectiveFrequency, type AlertFrequency, type RadarZone} from '@/lib/radar-plans';

type Pending = {
  desde: number;
  eventos: {id: number; proyectoId: string}[];
  cuentas: {userId: string; plan: string; estado: RadarAccount['estado']; periodoFin: string | null; equipo: RadarTeamOwner | null; zonas: RadarZone[]; cartera: string[]; busquedas: {id: string; filters: unknown}[]}[];
};

type Card = {
  id: string; titulo: string; municipio: string | null; provincia: string | null; etapa: string;
  viviendas: number | null; superficieM2: number | null; edificabilidadM2: number | null;
  promotor: string | null; hito: string | null; hitoFecha: string | null;
};
type Delivery = {
  cuenta: RadarAccount;
  avisos: {id: number; motivo: 'cartera' | 'busqueda'; busqueda: string | null;
    evento: {tipo: string; detalle: Record<string, unknown>; hechoFecha: string | null}; tarjeta: Card | null}[];
};

const number = new Intl.NumberFormat('es-ES', {maximumFractionDigits: 0});

/**
 * Paso 1: cruza los eventos nuevos con la cartera y las búsquedas guardadas de
 * cada cuenta con avisos activos, dentro de su zona contratada.
 */
export async function computeAlerts() {
  const pending = await adminRpc<Pending>('radar_avisos_pendientes');
  if (!pending.eventos.length) return {events: 0, alerts: 0};
  if (!pending.desde) {
    // Primera pasada (cursor sin fijar): el punto de partida es el último evento; el historial no avisa.
    await adminRpc<number>('radar_avisos_registrar', {p: [], p_hasta: Math.max(...pending.eventos.map(event => event.id))});
    return {events: 0, alerts: 0, start: true};
  }
  const byProject = new Map<string, number[]>();
  for (const event of pending.eventos) byProject.set(event.proyectoId, [...(byProject.get(event.proyectoId) || []), event.id]);
  const projectIds = [...byProject.keys()];
  const rows: {userId: string; eventoId: number; proyectoId: string; motivo: string; busquedaId: string | null}[] = [];

  for (const account of pending.cuentas) {
    const plan = effectivePlan(account);
    if (!plan.alerts.some(frequency => frequency !== 'nunca')) continue;
    const add = (projectId: string, motivo: string, busquedaId: string | null) => {
      for (const eventoId of byProject.get(projectId) || []) rows.push({userId: account.userId, eventoId, proyectoId: projectId, motivo, busquedaId});
    };
    for (const projectId of account.cartera) if (byProject.has(projectId)) add(projectId, 'cartera', null);

    const zones = zonesForPlan(plan, account.zonas);
    const zone = plan.zone.type === 'nacional' || !zones.length ? {} : zoneParams(zones);
    for (const search of plan.searchAlerts ? account.busquedas : []) {
      const filters = readFilters(search.filters);
      if (!filters) continue;
      const scoped = {...filters, alcance: plan.scopes.includes(filters.alcance) ? filters.alcance : plan.scopes[0], followed: false};
      const result = await radarSearch(scoped, 'date', 1, false, [], {...zone, ids: projectIds, porPagina: projectIds.length});
      for (const row of result.rows) add(row.id, 'busqueda', search.id);
    }
  }
  const last = Math.max(...pending.eventos.map(event => event.id));
  // Un evento que llega por cartera y por búsqueda genera un solo aviso (el de cartera, primero).
  const alerts = await adminRpc<number>('radar_avisos_registrar', {p: rows, p_hasta: last});
  return {events: pending.eventos.length, alerts};
}

export function changeText(tipo: string, detalle: Record<string, unknown>) {
  if (tipo === 'nueva_operacion') return 'Nueva operación';
  if (tipo === 'nuevo_hito') return 'Nuevo hito';
  if (tipo === 'avance_etapa') return `Avanza a ${String(detalle.despues || 'otra etapa')}`;
  if (detalle.campo === 'viviendas') return 'Viviendas cuantificadas';
  if (detalle.campo === 'superficie') return 'Superficie documentada';
  if (detalle.campo === 'promotor') return 'Promotor identificado';
  return 'Dato nuevo';
}

function digestItem(alert: Delivery['avisos'][number], appUrl: string, fullCards: boolean): DigestItem | null {
  const card = alert.tarjeta;
  if (!card) return null;
  const facts = fullCards ? [
    card.viviendas ? `${number.format(card.viviendas)} viviendas` : null,
    card.edificabilidadM2 ? `${number.format(card.edificabilidadM2)} m² edificables` : card.superficieM2 ? `${number.format(card.superficieM2)} m² de ámbito` : null,
    card.promotor ? `Promotor: ${card.promotor.slice(0, 80)}` : null,
  ].filter((fact): fact is string => Boolean(fact)) : [];
  return {
    title: card.titulo,
    place: [card.municipio, card.provincia !== card.municipio ? card.provincia : null].filter(Boolean).join(', '),
    change: changeText(alert.evento.tipo, alert.evento.detalle),
    milestone: card.hito ? `${card.hito}${card.hitoFecha ? ` · ${new Date(`${card.hitoFecha}T00:00:00Z`).toLocaleDateString('es-ES', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'})}` : ''}` : null,
    reason: alert.motivo === 'cartera' ? 'Está en tu cartera' : `Coincide con tu búsqueda «${alert.busqueda || 'guardada'}»`,
    url: `${appUrl}/radar?o=${encodeURIComponent(card.id)}`,
    facts,
  };
}

const HOUR = 3_600_000;
/** ¿Toca enviar con esta frecuencia? (la consulta ya filtra por la elegida; esto aplica la que permite el plan). */
function due(frequency: AlertFrequency, last: string | null) {
  if (frequency === 'nunca') return false;
  if (frequency === 'inmediata') return true;
  const elapsed = last ? Date.now() - new Date(last).getTime() : Infinity;
  return elapsed >= (frequency === 'diaria' ? 20 : 164) * HOUR;
}

/** Paso 2: envía el resumen a las cuentas a las que les toca según su frecuencia. */
export async function deliverAlerts(appUrl: string, force = false) {
  const deliveries = await adminRpc<Delivery[]>('radar_envios_pendientes', {p_forzar: force});
  const report: {email: string; alerts: number; delivered: boolean; error?: string}[] = [];
  for (const {cuenta, avisos} of deliveries) {
    const plan = effectivePlan(cuenta);
    const frequency = effectiveFrequency(plan, cuenta.avisoFrecuencia);
    if (!force && !due(frequency, cuenta.ultimoEnvioAt)) continue;
    const items = avisos.map(alert => digestItem(alert, appUrl, plan.fullCards)).filter((item): item is DigestItem => item !== null);
    const ids = avisos.map(alert => alert.id);
    try {
      if (!items.length) throw new Error('Sin fichas que mostrar');
      const {delivered} = await sendRadarMail(digestMail(cuenta.email, items.slice(0, 40), `${appUrl}/radar`, `${appUrl}/radar/baja?t=${cuenta.bajaToken}`, ALERT_LABEL[frequency], `${appUrl}/api/radar/avisos/baja?t=${cuenta.bajaToken}`));
      await adminRpc('radar_envio_registrar', {p_user: cuenta.userId, p_avisos: ids, p_ok: true, p_error: delivered ? null : 'Solo bandeja local'});
      report.push({email: cuenta.email, alerts: items.length, delivered});
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Error de envío';
      await adminRpc('radar_envio_registrar', {p_user: cuenta.userId, p_avisos: ids, p_ok: false, p_error: message.slice(0, 500)});
      report.push({email: cuenta.email, alerts: items.length, delivered: false, error: message});
    }
  }
  return report;
}


/**
 * Solo desarrollo: manda a la propia cuenta un resumen con las operaciones
 * reales de su cartera como si hubieran cambiado. No escribe nada en la base.
 */
export async function simulateDigest(account: RadarAccount, appUrl: string) {
  const plan = effectivePlan(account);
  const space = await adminRpc<{items: {opportunity_id: string}[]}>('radar_espacio', {p_user: account.userId});
  const ids = space.items.map(item => item.opportunity_id).slice(0, 6);
  if (!ids.length) throw new Error('Añade alguna operación a tu cartera para simular el aviso.');
  const records = await radarRecords(ids);
  const items: DigestItem[] = records.map(record => ({
    title: record.title,
    place: [record.municipality, record.province !== record.municipality ? record.province : null].filter(Boolean).join(', '),
    change: '[Simulación] Nuevo hito',
    milestone: record.events[0]?.label || null,
    reason: 'Está en tu cartera',
    url: `${appUrl}/radar?o=${encodeURIComponent(record.id)}`,
    facts: plan.fullCards ? [
      record.homes.value ? `${number.format(record.homes.value)} viviendas` : null,
      record.buildable.value ? `${number.format(record.buildable.value)} m² edificables` : record.surface ? `${number.format(record.surface)} m² de ámbito` : null,
      record.promoter ? `Promotor: ${record.promoter.name.slice(0, 80)}` : null,
    ].filter((fact): fact is string => Boolean(fact)) : [],
  }));
  const frequency = ALERT_LABEL[effectiveFrequency(plan, account.avisoFrecuencia)];
  return sendRadarMail(digestMail(account.email, items, `${appUrl}/radar`, `${appUrl}/radar/baja?t=${account.bajaToken}`, frequency, `${appUrl}/api/radar/avisos/baja?t=${account.bajaToken}`));
}
