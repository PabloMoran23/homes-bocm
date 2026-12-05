'use client';

import {useCallback, useEffect, useMemo, useRef, useState} from 'react';
import {validSearch, type RadarItem, type RadarSearch} from '@/lib/radar';
import {radarPlan, type AlertFrequency, type BillingInterval, type RadarPaidPlanId, type RadarPlan, type RadarZone} from '@/lib/radar-plans';
import {radarFetch, radarSignOut, useRadarSession} from './radarSession';
import {announceUnreadAlerts} from '@/components/TierProvider';

export type RadarAccountView = {
  email: string;
  plan: RadarPlan['id'];
  subscribedPlan: RadarPlan['id'];
  status: 'activa' | 'prueba' | 'impago' | 'cancelada';
  periodEnd: string | null;
  hasBilling: boolean;
  zones: RadarZone[];
  alertFrequency: AlertFrequency;
  lastDigestAt: string | null;
  unreadAlerts: number;
  firstStepsDone: boolean;
};
export type RadarTeamView = {
  memberOf: string | null;
  canManage: boolean;
  seats: number;
  members: {email: string; joined: boolean; invitedAt: string; joinedAt: string | null}[];
};
type Snapshot = {
  configured: {accounts: boolean; mail: boolean; payments: boolean};
  account: RadarAccountView | null;
  team?: RadarTeamView;
  workspace: {searches: (RadarSearch & {alerts?: boolean})[]; items: RadarItem[]} | null;
};
type Workspace = {items: Record<string, RadarItem>; searches: (RadarSearch & {alerts?: boolean})[]};
const EMPTY: Workspace = {items: {}, searches: []};

async function readError(response: Response) {
  const body = await response.json().catch(() => null) as {error?: string; code?: string} | null;
  return {message: body?.error || 'No se pudo completar la operación.', limit: body?.code === 'plan_limit'};
}

/** Sesión, cuenta, plan y espacio de trabajo del usuario (todo vía /api/radar). */
export function useRadarAccount() {
  const {user: sessionUser, ready: sessionReady} = useRadarSession();
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [limitHit, setLimitHit] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);
  const token = sessionUser?.id || null;
  const sequence = useRef(0);

  const load = useCallback(async () => {
    const version = ++sequence.current;
    try {
      const response = await radarFetch('/api/radar/cuenta');
      if (!response.ok) throw new Error();
      const next = await response.json() as Snapshot;
      if (version === sequence.current) {setSnapshot(next); setLoadFailed(false); setError('');}
    } catch {
      if (version === sequence.current) {setLoadFailed(true); setError('No se pudo cargar tu cuenta.');}
    }
  }, []);

  useEffect(() => {
    if (!sessionReady) return;
    queueMicrotask(() => void load());
  }, [sessionReady, token, load]);

  const call = useCallback(async (body: Record<string, unknown>, success: string) => {
    setBusy(true); setError(''); setMessage(''); setLimitHit(false);
    try {
      const response = await radarFetch('/api/radar/cuenta', {method: 'POST', body: JSON.stringify(body)});
      if (!response.ok) {
        const failure = await readError(response);
        setError(failure.message);
        setLimitHit(failure.limit);
        return false;
      }
      setSnapshot(await response.json() as Snapshot);
      if (success) setMessage(success);
      return true;
    } catch {
      setError('No se pudo guardar. Revisa tu conexión.');
      return false;
    } finally {
      setBusy(false);
    }
  }, []);

  const account = snapshot?.account || null;
  // La cabecera muestra el mismo contador que la pestaña Avisos: se publica con cada carga
  // de la cuenta (aunque el número no cambie, la cabecera puede tener otro más viejo).
  useEffect(() => {if (account) announceUnreadAlerts(account.unreadAlerts);}, [account]);
  // Memorizado: un objeto nuevo en cada render hace que el radar repita la búsqueda sin parar.
  const rawWorkspace = snapshot?.workspace;
  const workspace: Workspace = useMemo(() => rawWorkspace ? {
    items: Object.fromEntries(rawWorkspace.items.map(item => [item.opportunity_id, item])),
    searches: rawWorkspace.searches,
  } : EMPTY, [rawWorkspace]);

  const requireAccount = () => {
    if (account) return true;
    setError('Entra en tu cuenta para guardar búsquedas y operaciones.');
    return false;
  };

  return {
    // Listo también si falló la carga: la página enseña el error y «Reintentar».
    ready: sessionReady && (snapshot !== null || loadFailed),
    loadFailed,
    configured: snapshot?.configured || {accounts: false, mail: false, payments: false},
    user: account ? {email: account.email} : null,
    account,
    team: snapshot?.team || null,
    plan: radarPlan(account?.plan),
    workspace,
    busy, message, error, limitHit,
    accountsEnabled: snapshot?.configured.accounts ?? false,
    clearFeedback: () => {setError(''); setMessage(''); setLimitHit(false);},
    reload: load,
    signIn(next?: string) {
      window.location.assign(`/entrar?next=${encodeURIComponent(next || window.location.pathname + window.location.search)}`);
    },
    async signOut() {
      await radarSignOut();
      window.location.assign('/');
    },
    savePreferences: (patch: {zones?: RadarZone[]; alertFrequency?: AlertFrequency}) => call({action: 'preferences', ...patch}, 'Preferencias guardadas.'),
    /** Marca los primeros pasos como hechos para no volver a mostrarlos. */
    finishFirstSteps: () => call({action: 'preferences', firstStepsDone: true}, ''),
    async saveSearch(search: RadarSearch & {alerts?: boolean}) {
      if (!requireAccount() || !validSearch(search)) return false;
      return call({action: 'saveSearch', search}, 'Búsqueda guardada.');
    },
    async removeSearch(id: string) {
      return requireAccount() && call({action: 'removeSearch', id}, 'Búsqueda eliminada.');
    },
    async saveItem(item: RadarItem) {
      if (!requireAccount()) return false;
      return call({action: 'saveItem', item}, 'Seguimiento guardado.');
    },
    async removeItem(id: string) {
      return requireAccount() && call({action: 'removeItem', id}, 'Operación retirada de la cartera.');
    },
    inviteMember: (email: string) => call({action: 'inviteMember', email}, `Invitación enviada a ${email.trim().toLowerCase()}.`),
    removeMember: (email: string) => call({action: 'removeMember', email}, 'Persona quitada del equipo.'),
    leaveTeam: () => call({action: 'leaveTeam'}, 'Has salido del equipo.'),
    async checkout(plan: RadarPaidPlanId, interval: BillingInterval = 'mensual') {
      if (!requireAccount()) return;
      setBusy(true); setError('');
      try {
        const response = await radarFetch('/api/radar/pago', {method: 'POST', body: JSON.stringify({action: 'checkout', plan, interval})});
        if (!response.ok) {setError((await readError(response)).message); return;}
        const result = await response.json() as {url?: string; changed?: boolean};
        if (result.url) window.location.assign(result.url);
        else {await load(); setMessage('Plan cambiado.');}
      } catch {
        setError('No se pudo conectar con el pago. Revisa tu conexión e inténtalo de nuevo.');
      } finally {setBusy(false);}
    },
    async portal() {
      setBusy(true); setError('');
      try {
        const response = await radarFetch('/api/radar/pago', {method: 'POST', body: JSON.stringify({action: 'portal'})});
        if (!response.ok) {setError((await readError(response)).message); return;}
        window.location.assign((await response.json() as {url: string}).url);
      } catch {
        setError('No se pudo conectar con el pago. Revisa tu conexión e inténtalo de nuevo.');
      } finally {setBusy(false);}
    },
    async confirmPayment(sessionId: string | null) {
      try {
        const response = await radarFetch('/api/radar/pago', {method: 'POST', body: JSON.stringify(sessionId ? {action: 'confirm', sessionId} : {action: 'refresh'})});
        await load();
        if (response.ok) setMessage(sessionId ? 'Pago confirmado: tu plan ya está activo.' : 'Facturación actualizada.');
        else setError((await readError(response)).message);
      } catch {
        setError('No se pudo comprobar el pago. Recarga la página en un momento.');
      }
    },
  };
}
