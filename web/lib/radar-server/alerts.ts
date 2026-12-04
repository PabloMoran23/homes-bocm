import 'server-only';

import {adminRpc} from '@/lib/radar-server/admin';
import {effectivePlan, zonesForPlan, type RadarAccount, type RadarTeamOwner} from '@/lib/radar-server/account';
import {zoneParams} from '@/lib/radar-plans';
import {digestMail, type DigestItem} from '@/lib/radar-server/emails';
import {sendRadarMail} from '@/lib/radar-server/mail';
import {signAviso} from '@/lib/radar-server/email-link';
import {radarMatchingIds, radarRecords} from '@/lib/radar-live';
import {basicFilters, readFilters} from '@/lib/radar';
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
  /** Avisos pendientes en total (el correo lleva los 40 más recientes). */
  pendientes?: number;
  avisos: {id: number; motivo: 'cartera' | 'busqueda'; busqueda: string | null; creadoAt?: string;
    evento: {tipo: string; detalle: Record<string, unknown>; hechoFecha: string | null}; tarjeta: Card | null}[];
};

const number = new Intl.NumberFormat('es-ES', {maximumFractionDigits: 0});

/** Eventos por tanda: el cursor avanza al terminar cada una (nada se pierde si se corta). */
const EVENT_BATCH = 1000;

/**
 * Paso 1: cruza los eventos nuevos con la cartera y las búsquedas guardadas de
 * cada cuenta con avisos activos, dentro de su zona contratada. Va por tandas
 * de eventos y registra cada una con su cursor; una búsqueda que falla no para
 * las demás.
 */
export async function computeAlerts(deadline: number) {
  const pending = await adminRpc<Pending>('radar_avisos_pendientes');
  if (!pending.eventos.length) return {events: 0, alerts: 0};
  if (!pending.desde) {
    // Primera pasada (cursor sin fijar): el punto de partida es el último evento; el historial no avisa.
    await adminRpc<number>('radar_avisos_registrar', {p: [], p_hasta: Math.max(...pending.eventos.map(event => event.id))});
    return {events: 0, alerts: 0, start: true};
  }
  const events = [...pending.eventos].sort((x, y) => x.id - y.id);
  let processed = 0;
  let alerts = 0;
  const failures: string[] = [];
  let outOfTime = false;
  batches: for (let i = 0; i < events.length; i += EVENT_BATCH) {
    if (Date.now() > deadline) {outOfTime = true; break;}
    const batch = events.slice(i, i + EVENT_BATCH);
    const byProject = new Map<string, number[]>();
    for (const event of batch) byProject.set(event.proyectoId, [...(byProject.get(event.proyectoId) || []), event.id]);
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
      // Un plan por zona sin zona elegida solo recibe avisos de su cartera, nunca de toda España.
      const searchesAllowed = plan.searchAlerts && (plan.zone.type === 'nacional' || zones.length > 0);
      const zone = plan.zone.type === 'nacional' ? {} : zoneParams(zones);
      for (const search of searchesAllowed ? [...account.busquedas].sort((x, y) => x.id.localeCompare(y.id)).slice(0, plan.maxSearches) : []) {
        // Sin tiempo: se deja la tanda sin terminar (se repite en la próxima pasada).
        if (Date.now() > deadline) {outOfTime = true; break;}
        const filters = readFilters(search.filters);
        if (!filters) continue;
        const usable = plan.advancedFilters ? filters : basicFilters(filters);
        const scoped = {...usable, alcance: plan.scopes.includes(usable.alcance) ? usable.alcance : plan.scopes[0], followed: false};
        try {
          for (const id of await radarMatchingIds(scoped, {...zone, ids: projectIds})) add(id, 'busqueda', search.id);
        } catch (error) {
          failures.push(`${account.userId}/${search.id}: ${error instanceof Error ? error.message : 'error'}`);
        }
      }
    }
    // Un evento que llega por cartera y por búsqueda genera un solo aviso (el de cartera, primero).
    // Si alguna búsqueda falló o faltó tiempo, se guardan los avisos encontrados pero el cursor
    // no avanza: la tanda se repite (el registro no duplica). Tras 3 pasadas seguidas sin poder
    // completarla se avanza igualmente, para que una búsqueda rota no bloquee a todos.
    // Cuentan como intento fallido las búsquedas que fallan, y quedarse sin tiempo solo si ni
    // siquiera la primera tanda de la pasada cabe (una tanda demasiado grande). Una cola larga
    // que avanza tanda a tanda no cuenta: se sigue en la próxima pasada sin rendirse.
    const complete = failures.length === 0 && !outOfTime;
    let advance = complete;
    if (!complete && (failures.length > 0 || processed === 0)) {
      const attempts = await adminRpc<number>('radar_avisos_reintento', {p_fallo: true});
      advance = attempts >= 3;
      if (advance) console.error('[radar avisos] búsquedas que fallan 3 pasadas seguidas: se avanza', {desde: batch[0].id, hasta: batch[batch.length - 1].id, failures: failures.slice(0, 10)});
    }
    alerts += await adminRpc<number>('radar_avisos_registrar', {p: rows, p_hasta: advance ? batch[batch.length - 1].id : pending.desde});
    // Cada tanda completada (o abandonada) reinicia el contador de intentos.
    if (advance) await adminRpc('radar_avisos_reintento', {p_fallo: false}).catch(() => undefined);
    if (!complete) break batches;
    processed += batch.length;
  }
  if (failures.length) console.error('[radar avisos] búsquedas que fallaron', failures.slice(0, 20));
  return {events: processed, pending: events.length - processed, alerts, failures: failures.length, outOfTime};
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

/** Enlace a una ficha desde el correo: ?via=aviso para la analítica y, con el aviso firmado, para anotar el clic. */
export function emailLink(appUrl: string, opportunityId?: string, aviso?: number) {
  const params = new URLSearchParams();
  if (opportunityId) params.set('o', opportunityId);
  params.set('via', 'aviso');
  const token = aviso ? signAviso(aviso) : null;
  if (aviso && token) { params.set('a', String(aviso)); params.set('t', token); }
  return `${appUrl}/radar?${params}`;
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
    title: card.titulo || 'Operación sin título',
    place: [card.municipio, card.provincia !== card.municipio ? card.provincia : null].filter(Boolean).join(', '),
    change: changeText(alert.evento.tipo, alert.evento.detalle),
    milestone: card.hito ? `${card.hito}${card.hitoFecha ? ` · ${new Date(`${card.hitoFecha}T00:00:00Z`).toLocaleDateString('es-ES', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'})}` : ''}` : null,
    reason: alert.motivo === 'cartera' ? 'Está en tu cartera' : `Coincide con tu búsqueda «${alert.busqueda || 'guardada'}»`,
    group: alert.motivo === 'cartera' ? 'Tu cartera' : `Tu búsqueda «${alert.busqueda || 'guardada'}»`,
    url: emailLink(appUrl, card.id, alert.id),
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
export async function deliverAlerts(appUrl: string, force = false, deadline = Date.now() + 120_000) {
  // Una sola tanda de envíos a la vez (el cron puede llegar repetido o solaparse con uno manual).
  if (!await adminRpc<boolean>('radar_envios_reservar', {p_segundos: 600})) return [];
  const report: {email: string; alerts: number; delivered: boolean; error?: string}[] = [];
  try {
    const deliveries = await adminRpc<Delivery[]>('radar_envios_pendientes', {p_forzar: force});
    for (const {cuenta, avisos, pendientes} of deliveries) {
      if (Date.now() > deadline) break;
      const plan = effectivePlan(cuenta);
      const frequency = effectiveFrequency(plan, cuenta.avisoFrecuencia);
      if (!force && !due(frequency, cuenta.ultimoEnvioAt)) continue;
      const usable = (avisos || []).filter(alert => alert.tarjeta);
      // Avisos de fichas que ya no existen: se descartan para no reintentarlos cada hora.
      const orphans = (avisos || []).filter(alert => !alert.tarjeta).map(alert => alert.id);
      if (orphans.length) await adminRpc('radar_avisos_descartar', {p_user: cuenta.userId, p_avisos: orphans}).catch(() => undefined);
      const items = usable.map(alert => digestItem(alert, appUrl, plan.fullCards)).filter((item): item is DigestItem => item !== null);
      if (!items.length) continue;
      const ids = usable.map(alert => alert.id);
      let delivered = false;
      try {
        const more = Math.max(0, (pendientes || 0) - (avisos || []).length);
        ({delivered} = await sendRadarMail(digestMail(cuenta.email, items, emailLink(appUrl), `${appUrl}/radar/baja?t=${cuenta.bajaToken}`, ALERT_LABEL[frequency], `${appUrl}/api/radar/avisos/baja?t=${cuenta.bajaToken}`, more)));
      } catch (error) {
        const message = error instanceof Error ? error.message : 'Error de envío';
        await adminRpc('radar_envio_registrar', {p_user: cuenta.userId, p_avisos: ids, p_ok: false, p_error: message.slice(0, 500)}).catch(() => undefined);
        report.push({email: cuenta.email, alerts: items.length, delivered: false, error: message});
        continue;
      }
      // El correo ya ha salido: si falla el registro no se reintenta el envío (se anota y se sigue).
      try {
        await adminRpc('radar_envio_registrar', {p_user: cuenta.userId, p_avisos: ids, p_ok: true, p_error: delivered ? null : 'Solo bandeja local'});
        // Los avisos anteriores que no cabían en el correo quedan resumidos («y N más»): no se acumulan.
        const newest = (avisos || []).map(alert => alert.creadoAt).filter(Boolean).sort().at(-1);
        if (newest) await adminRpc('radar_avisos_cerrar', {p_user: cuenta.userId, p_hasta: newest});
      } catch (error) {
        console.error('[radar avisos] enviado pero sin registrar', cuenta.userId, error);
      }
      report.push({email: cuenta.email, alerts: items.length, delivered});
    }
  } finally {
    await adminRpc('radar_envios_liberar').catch(() => undefined);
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
    group: 'Tu cartera',
    url: emailLink(appUrl, record.id),
    facts: plan.fullCards ? [
      record.homes.value ? `${number.format(record.homes.value)} viviendas` : null,
      record.buildable.value ? `${number.format(record.buildable.value)} m² edificables` : record.surface ? `${number.format(record.surface)} m² de ámbito` : null,
      record.promoter ? `Promotor: ${record.promoter.name.slice(0, 80)}` : null,
    ].filter((fact): fact is string => Boolean(fact)) : [],
  }));
  const frequency = ALERT_LABEL[effectiveFrequency(plan, account.avisoFrecuencia)];
  return sendRadarMail(digestMail(account.email, items, emailLink(appUrl), `${appUrl}/radar/baja?t=${account.bajaToken}`, frequency, `${appUrl}/api/radar/avisos/baja?t=${account.bajaToken}`));
}
