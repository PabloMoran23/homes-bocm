'use client';

import {useMemo, useState} from 'react';
import {useRouter} from 'next/navigation';
import type {AdminRadarAccount, AdminRadarMetrics} from '@/lib/radar-server/admin-panel';
import {RADAR_PLAN_IDS, RADAR_PLANS, type RadarPlanId} from '@/lib/radar-plans';

const ESTADO: Record<AdminRadarAccount['estado'], string> = {activa: 'Activa', prueba: 'En prueba', impago: 'Impago', cancelada: 'Cancelada'};

function day(value: string | null) {
  return value ? new Date(value).toLocaleDateString('es-ES', {day: 'numeric', month: 'short', year: 'numeric'}) : '—';
}

function pct(part: number, total: number) {
  return total ? `${Math.round((part / total) * 100)} %` : '—';
}

function Tile({label, value, hint}: {label: string; value: number | string; hint?: string}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white px-4 py-3">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

function PlanForm({cuenta, onDone}: {cuenta: AdminRadarAccount; onDone: () => void}) {
  const router = useRouter();
  const [plan, setPlan] = useState<RadarPlanId>(cuenta.plan === 'gratis' ? 'profesional' : cuenta.plan);
  const [hasta, setHasta] = useState('');
  const [nota, setNota] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function save(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true); setError('');
    const response = await fetch('/api/admin/radar', {
      method: 'POST', headers: {'content-type': 'application/json'},
      body: JSON.stringify({userId: cuenta.userId, plan, hasta: plan === 'gratis' ? undefined : hasta || undefined, nota}),
    }).catch(() => null);
    const body = await response?.json().catch(() => null) as {error?: string} | null;
    setBusy(false);
    if (!response?.ok) return setError(body?.error || 'No se pudo guardar.');
    onDone();
    router.refresh();
  }

  return (
    <form onSubmit={save} className="flex flex-wrap items-end gap-2 rounded-lg bg-slate-50 p-3 text-sm">
      <label className="flex flex-col gap-1">Plan
        <select value={plan} onChange={event => setPlan(event.target.value as RadarPlanId)} className="rounded border border-slate-300 bg-white px-2 py-1">
          {RADAR_PLAN_IDS.map(id => <option key={id} value={id}>{RADAR_PLANS[id].name}{id === 'gratis' ? ' (quitar acceso)' : ''}</option>)}
        </select>
      </label>
      {plan !== 'gratis' && <label className="flex flex-col gap-1">Hasta (vacío = sin fin)
        <input type="date" value={hasta} min={new Date().toISOString().slice(0, 10)} onChange={event => setHasta(event.target.value)} className="rounded border border-slate-300 bg-white px-2 py-1" />
      </label>}
      <label className="flex min-w-48 flex-1 flex-col gap-1">Nota interna
        <input value={nota} maxLength={300} onChange={event => setNota(event.target.value)} placeholder="Motivo de la cortesía" className="rounded border border-slate-300 bg-white px-2 py-1" />
      </label>
      <button type="submit" disabled={busy} className="rounded-lg bg-[var(--portal-accent)] px-3 py-1.5 font-semibold text-white disabled:opacity-50">{busy ? 'Guardando…' : 'Guardar'}</button>
      <button type="button" onClick={onDone} className="rounded-lg px-3 py-1.5 text-slate-600 hover:bg-slate-200">Cancelar</button>
      {error && <p className="w-full text-red-700" role="alert">{error}</p>}
    </form>
  );
}

export function RadarAdminPanel({cuentas, metricas, openAccess}: {cuentas: AdminRadarAccount[]; metricas: AdminRadarMetrics; openAccess: boolean}) {
  const [query, setQuery] = useState('');
  const [editing, setEditing] = useState<string | null>(null);
  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? cuentas.filter(c => c.email.includes(q) || c.plan.includes(q) || c.equipo?.titularEmail.includes(q)) : cuentas;
  }, [cuentas, query]);
  const m = metricas;

  return (
    <div className="space-y-8">
      {openAccess && <p className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-900">
        <strong>Acceso abierto activo:</strong> toda cuenta con sesión usa el plan Equipo, sea cual sea el plan guardado. Los cambios de plan se aplicarán cuando se cierre (<code>NEXT_PUBLIC_RADAR_ABIERTO=0</code>).
      </p>}

      <section aria-labelledby="radar-embudo">
        <h2 id="radar-embudo" className="mb-3 text-lg font-semibold text-slate-900">Embudo</h2>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Tile label="Registros" value={m.cuentas.total} hint={`${m.cuentas.ultimos30} en 30 días`} />
          <Tile label="Han ido al pago" value={m.cuentas.checkout} hint={`${pct(m.cuentas.checkout, m.cuentas.total)} de registros`} />
          <Tile label="En prueba" value={m.cuentas.prueba} hint={`${m.cuentas.suscritas} con suscripción`} />
          <Tile label="Pagando" value={m.cuentas.pago} hint={`${pct(m.cuentas.pago, m.cuentas.total)} de registros · ${m.cuentas.impago} impago · ${m.cuentas.canceladas} canceladas`} />
        </div>
        <p className="mt-2 text-xs text-slate-500">Estado actual de cada cuenta (no hay histórico de cambios). «Han ido al pago» = tienen cliente en Stripe.</p>
      </section>

      <section aria-labelledby="radar-uso">
        <h2 id="radar-uso" className="mb-3 text-lg font-semibold text-slate-900">Uso</h2>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Tile label="Cuentas con avisos" value={m.cuentas.conAvisos} hint="Frecuencia elegida y algo que vigilar" />
          <Tile label="Búsquedas guardadas" value={m.busquedas.total} hint={`${m.busquedas.conAviso} con aviso · ${m.cartera} en cartera`} />
          <Tile label="Avisos enviados (30 d)" value={m.envios30.avisos} hint={`${m.envios30.correos} correos · ${m.envios30.fallidos} fallidos`} />
          <Tile label="Equipos" value={m.equipos.titulares} hint={`${m.equipos.unidos} miembros · ${m.equipos.pendientes} invitaciones pendientes`} />
        </div>
        <p className="mt-2 text-xs text-slate-500">
          Planes guardados: {RADAR_PLAN_IDS.map(id => `${RADAR_PLANS[id].name} ${m.cuentas.porPlan[id] ?? 0}`).join(' · ')} · {m.cuentas.cortesia} de cortesía
        </p>
      </section>

      <section aria-labelledby="radar-cuentas">
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <h2 id="radar-cuentas" className="mr-auto text-lg font-semibold text-slate-900">Cuentas ({cuentas.length})</h2>
          <input type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="Buscar por correo o plan" aria-label="Buscar cuentas"
            className="w-64 rounded-lg border border-slate-300 px-3 py-1.5 text-sm" />
        </div>
        <div className="relative w-0 min-w-full overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="w-full min-w-[900px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-3 py-2">Cuenta</th>
                <th className="px-3 py-2">Plan guardado</th>
                <th className="px-3 py-2">Plan en uso</th>
                <th className="px-3 py-2">Equipo</th>
                <th className="px-3 py-2 text-right">Búsq.</th>
                <th className="px-3 py-2 text-right">Cartera</th>
                <th className="px-3 py-2">Avisos</th>
                <th className="px-3 py-2">Último acceso</th>
                <th className="px-3 py-2"><span className="sr-only">Acciones</span></th>
              </tr>
            </thead>
            <tbody>
              {shown.map(c => {
                const locked = c.suscripcion && c.estado !== 'cancelada';
                return [
                  <tr key={c.userId} className="border-t border-slate-100 align-top">
                    <td className="px-3 py-2"><p className="font-medium text-slate-900">{c.email}</p><p className="text-xs text-slate-500">Alta {day(c.creadoAt)}</p></td>
                    <td className="px-3 py-2">
                      <p>{RADAR_PLANS[c.plan]?.name || c.plan} · {ESTADO[c.estado]}</p>
                      <p className="text-xs text-slate-500">
                        {c.cortesia ? `Cortesía${c.periodoFin ? ` hasta ${day(c.periodoFin)}` : ' sin fin'}` : c.suscripcion ? `Stripe${c.periodoFin ? ` · ${day(c.periodoFin)}` : ''}` : c.periodoFin ? `Hasta ${day(c.periodoFin)}` : ''}
                      </p>
                    </td>
                    <td className="px-3 py-2">{RADAR_PLANS[c.planEfectivo].name}</td>
                    <td className="px-3 py-2 text-xs">
                      {c.equipo ? <>Miembro de {c.equipo.titularEmail}</>
                        : c.miembros.length ? <>Titular · {c.miembros.filter(x => x.joined).length}/{c.miembros.length} unidos<br /><span className="text-slate-500">{c.miembros.map(x => x.email).join(', ')}</span></>
                        : '—'}
                    </td>
                    <td className="px-3 py-2 text-right tabular-nums">{c.busquedas}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{c.cartera}</td>
                    <td className="px-3 py-2 text-xs">{c.avisoFrecuencia}{c.ultimoEnvioAt ? <><br /><span className="text-slate-500">último {day(c.ultimoEnvioAt)}</span></> : null}</td>
                    <td className="px-3 py-2 text-xs">{day(c.ultimoAcceso)}</td>
                    <td className="px-3 py-2 text-right">
                      <button type="button" disabled={locked} title={locked ? 'Tiene suscripción en Stripe: se gestiona allí' : undefined}
                        onClick={() => setEditing(editing === c.userId ? null : c.userId)}
                        className="whitespace-nowrap rounded-lg px-2 py-1 text-sm font-medium text-[var(--portal-accent)] hover:bg-slate-100 disabled:cursor-not-allowed disabled:text-slate-400">
                        Cambiar plan
                      </button>
                    </td>
                  </tr>,
                  editing === c.userId && <tr key={`${c.userId}-form`}><td colSpan={9} className="px-3 pb-3"><PlanForm cuenta={c} onDone={() => setEditing(null)} /></td></tr>,
                ];
              })}
              {!shown.length && <tr><td colSpan={9} className="px-3 py-6 text-center text-slate-500">Ninguna cuenta coincide.</td></tr>}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
