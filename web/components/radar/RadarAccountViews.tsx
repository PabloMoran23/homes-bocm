'use client';

import {GOOGLE_ENABLED} from '@/lib/auth/routes';
import {useEffect, useRef, useState} from 'react';
import {trackEvent} from '@/lib/analytics';
import {EMPTY_FILTERS, type RadarCatalogInfo, type RadarFilters} from '@/lib/radar';
import {
  ALERT_FREQUENCIES, ALERT_LABEL, BILLING_INTERVALS, MUNICIPIO_POR_DISTRITOS, OPEN_ACCESS, planPrice, RADAR_PLAN_IDS, RADAR_PLANS, isPaidPlan, zoneFits,
  type AlertFrequency, type BillingInterval, type RadarPlan, type RadarPlanId, type RadarZone,
} from '@/lib/radar-plans';
import {RadarDialog, formatDate} from './RadarDetails';
import {approxCount, relativeDate} from './radarFormat';
import {radarFetch} from './radarSession';
import type {useRadarAccount} from './useRadarAccount';
import styles from './RadarApp.module.css';

type Account = ReturnType<typeof useRadarAccount>;

const STATUS_LABEL = {activa: 'Activo', prueba: 'En prueba', impago: 'Pago pendiente', cancelada: 'Cancelado'} as const;
const euro = (value: number) => new Intl.NumberFormat('es-ES', {style: 'currency', currency: 'EUR', maximumFractionDigits: 0}).format(value);

/** Plan inmediatamente superior (para sugerir mejoras). */
export function nextPlan(id: RadarPlanId) {
  return RADAR_PLANS[RADAR_PLAN_IDS[Math.min(RADAR_PLAN_IDS.indexOf(id) + 1, RADAR_PLAN_IDS.length - 1)]];
}

/** Primer plan que incluye una capacidad (para los mensajes «desde el plan X»). */
export function planWith(test: (id: RadarPlanId) => boolean) {
  return RADAR_PLANS[RADAR_PLAN_IDS.find(test) || 'equipo'];
}

/** Plan que el usuario pulsó antes de entrar (para llevarle al pago al volver, y solo entonces). */
const PLAN_ELEGIDO = 'homes:plan-elegido';

const euroCents = (value: number) => new Intl.NumberFormat('es-ES', {style: 'currency', currency: 'EUR', minimumFractionDigits: 2}).format(value);
const INTERVAL_LABEL: Record<BillingInterval, string> = {mensual: 'Mensual', anual: 'Anual · 2 meses gratis'};

export function RadarPlans({account, onSignIn}: {account: Account; onSignIn: (next?: string) => void}) {
  // Plan contratado de verdad (el acceso abierto y el equipo no cuentan como contratados).
  const data = account.account;
  const [now] = useState(() => Date.now());
  const lapsed = Boolean(data) && (data!.status === 'cancelada' || data!.status === 'impago')
    && (!data!.periodEnd || new Date(data!.periodEnd).getTime() < now);
  const current = data ? (lapsed ? 'gratis' : data.subscribedPlan) : null;
  const viaTeam = account.team?.memberOf || null;
  const [interval, setBilling] = useState<BillingInterval>('mensual');
  const autoStarted = useRef(false);

  useEffect(() => { trackEvent('planes_ver', {}); }, []);

  // Quien eligió un plan sin cuenta vuelve aquí tras entrar con ?plan=…: se le
  // lleva directo al pago, sin tener que volver a pulsar.
  useEffect(() => {
    if (autoStarted.current || !account.ready || !account.account || OPEN_ACCESS || !account.configured.payments) return;
    const params = new URLSearchParams(window.location.search);
    const wanted = params.get('plan');
    // Solo si el propio usuario pulsó ese plan antes de entrar (no por un enlace de fuera)
    // y si no tiene ya una suscripción: un cambio de plan nunca se lanza solo.
    let elegido: string | null = null;
    try { elegido = sessionStorage.getItem(PLAN_ELEGIDO); sessionStorage.removeItem(PLAN_ELEGIDO); } catch { /* sin almacenamiento: no se lanza */ }
    if (!wanted || !isPaidPlan(wanted) || elegido !== wanted || (current && current !== 'gratis') || viaTeam) return;
    autoStarted.current = true;
    const periodo = params.get('periodo') === 'anual' ? 'anual' : 'mensual';
    params.delete('plan'); params.delete('periodo');
    window.history.replaceState(null, '', `${window.location.pathname}${params.size ? `?${params}` : ''}`);
    trackEvent('pago_inicio', {plan: wanted, periodo});
    void account.checkout(wanted, periodo);
  }, [account, current, viaTeam]);

  const elegir = (id: RadarPlanId) => {
    trackEvent('planes_elegir', {plan: id, periodo: interval});
    if (!account.account) {
      if (isPaidPlan(id)) {
        try { sessionStorage.setItem(PLAN_ELEGIDO, id); } catch { /* sin almacenamiento: tendrá que volver a pulsar */ }
      }
      onSignIn(isPaidPlan(id) ? `/planes?plan=${id}&periodo=${interval}` : '/planes');
      return;
    }
    if (isPaidPlan(id)) {
      trackEvent('pago_inicio', {plan: id, periodo: interval});
      void account.checkout(id, interval);
    }
  };

  return (
    <section className={styles.workspacePanel} aria-labelledby="plans-title">
      <header className={styles.pageHeader}>
        <div><p className={styles.kicker}>Planes</p><h1 id="plans-title">Entérate el primero, con la información más completa</h1>
          <p>Cifras, promotor, documentos y análisis de cada proyecto, y aviso diario de lo nuevo en tu zona. Prueba Profesional o Equipo 14 días gratis y cancela cuando quieras desde tu cuenta. Precios sin IVA.</p></div>
      </header>
      {account.ready && !account.loadFailed && !account.configured.payments && <p className={styles.status}>Los pagos aún no están configurados en este entorno.</p>}
      <div className={styles.billingToggle} role="radiogroup" aria-label="Periodo de facturación">
        {BILLING_INTERVALS.map(value => <button key={value} type="button" role="radio" aria-checked={interval === value}
          onClick={() => setBilling(value)}>{INTERVAL_LABEL[value]}</button>)}
      </div>
      <div className={styles.planGrid}>
        {RADAR_PLAN_IDS.map(id => {
          const plan = RADAR_PLANS[id];
          const isCurrent = current === id;
          return (
            <article key={id} className={styles.planCard} data-highlight={id === 'profesional'} data-current={isCurrent}>
              {id === 'profesional' && <span className={styles.planBadge}>El más elegido</span>}
              <h2>{plan.name}</h2>
              <p className={styles.planAudience}>{plan.audience}</p>
              {interval === 'anual' && plan.annualPrice
                ? <p className={styles.planPrice}><strong>{euro(planPrice(plan, 'anual'))}</strong> / año
                  <small>Equivale a {euroCents(plan.annualPrice / 12)} al mes · ahorras {euro(plan.price * 12 - plan.annualPrice)}</small></p>
                : <p className={styles.planPrice}><strong>{euro(plan.price)}</strong> / mes</p>}
              <p className={styles.planIncludes}>Qué incluye</p>
              <ul>{plan.features.map(feature => <li key={feature}>{feature}</li>)}</ul>
              {isCurrent ? <button type="button" className={styles.ghost} disabled>Tu plan actual</button>
                : viaTeam && id === 'equipo' ? <button type="button" className={styles.ghost} disabled>Lo tienes con el equipo de {viaTeam}</button>
                : !account.account ? <button type="button" className={id === 'profesional' ? styles.primary : styles.ghost} onClick={() => elegir(id)}>
                  {plan.price ? 'Probar 14 días gratis' : 'Crear cuenta gratis'}</button>
                : isPaidPlan(id) && OPEN_ACCESS ? <button type="button" className={styles.ghost} disabled>Disponible muy pronto</button>
                : isPaidPlan(id) ? <button type="button" className={id === 'profesional' ? styles.primary : styles.ghost}
                  disabled={account.busy || !account.configured.payments} onClick={() => elegir(id)}>
                  {current && current !== 'gratis' ? `Cambiar a ${plan.name}` : account.account.hasBilling ? `Contratar ${plan.name}` : 'Probar 14 días gratis'}</button>
                : <button type="button" className={styles.ghost} disabled={account.busy || !account.account.hasBilling} onClick={() => void account.portal()}>Cancelar desde facturación</button>}
            </article>
          );
        })}
      </div>
    </section>
  );
}

/** Nombre legible de una zona guardada. */
export function zoneLabel(zone: RadarZone, info: RadarCatalogInfo | null) {
  if (zone.type === 'distrito') return `Madrid · ${info?.districts.find(d => d.slug === zone.value)?.name || zone.value}`;
  if (zone.type === 'municipio') return info?.municipalities.find(m => m.slug === zone.value)?.name || zone.value;
  return zone.value;
}

/** Texto de lo que incluye la zona de un plan. */
export function zoneAllowance(plan: RadarPlan) {
  if (plan.zone.type === 'municipio') return `hasta ${plan.zone.max} ${plan.zone.max === 1 ? 'municipio' : 'municipios'} (en Madrid capital, distritos)`;
  return `${plan.zone.max} ${plan.zone.max === 1 ? 'provincia' : 'provincias'}`;
}

function ZoneEditor({account, info, onSaved, onPlans}: {account: Account; info: RadarCatalogInfo | null; onSaved?: () => void; onPlans?: () => void}) {
  const plan = account.plan;
  // Solo se editan las zonas que cuentan para el plan; las otras se conservan por si vuelve a otro plan.
  const all = account.account?.zones || [];
  const saved = all.filter(zone => zoneFits(plan, zone));
  const others = all.filter(zone => !zoneFits(plan, zone));
  const [zones, setZones] = useState<RadarZone[]>(saved);
  const [pick, setPick] = useState('');
  // Solo se reinicia cuando cambian las zonas guardadas (no con cualquier recarga de la cuenta).
  const savedKey = JSON.stringify(saved);
  useEffect(() => {queueMicrotask(() => setZones(JSON.parse(savedKey) as RadarZone[]));}, [savedKey]);
  if (plan.zone.type === 'nacional') return <p className={styles.muted}>Tu plan cubre toda España: no necesitas elegir zona.</p>;
  const isMunicipality = plan.zone.type === 'municipio';
  const full = zones.length >= plan.zone.max;
  const key = (zone: RadarZone) => `${zone.type}:${zone.value}`;
  const options: {zone: RadarZone; text: string}[] = isMunicipality ? [
    ...(info?.municipalities || []).filter(m => m.slug !== MUNICIPIO_POR_DISTRITOS)
      .map(m => ({zone: {type: 'municipio' as const, value: m.slug}, text: `${m.name} (${m.province}) · ${approxCount(m.recent)} novedades`})),
    ...(info?.districts || []).map(d => ({zone: {type: 'distrito' as const, value: d.slug}, text: `Madrid · ${d.name} (distrito) · ${approxCount(d.recent)} novedades`})),
  ].sort((x, y) => x.text.localeCompare(y.text, 'es'))
    : (info?.provinces || []).map(p => ({zone: {type: 'provincia' as const, value: p.name}, text: `${p.name} · ${approxCount(p.recent)} novedades`}));
  const changed = JSON.stringify(zones) !== JSON.stringify(saved);
  return (
    <div className={styles.stack}>
      <p className={styles.muted}>Tu plan {plan.name} incluye {zoneAllowance(plan)}. El explorador y los avisos se limitan a esta zona.</p>
      <div className={styles.tagGroup}>
        {zones.length ? zones.map(zone => <span key={key(zone)} className={styles.zoneChip}>{zoneLabel(zone, info)}
          <button type="button" aria-label={`Quitar ${zoneLabel(zone, info)}`} onClick={() => setZones(zones.filter(z => key(z) !== key(zone)))}>×</button></span>)
          : <span>Sin zona elegida</span>}
      </div>
      {!full && <div className={styles.fieldPair}>
        <label>{isMunicipality ? 'Añadir municipio o distrito de Madrid' : 'Añadir provincia'}
          <select value={pick} onChange={event => setPick(event.target.value)}>
            <option value="">Elige…</option>
            {options.filter(option => !zones.some(zone => key(zone) === key(option.zone))).map(option =>
              <option key={key(option.zone)} value={key(option.zone)}>{option.text}</option>)}
          </select>
        </label>
        <button type="button" className={styles.ghost} disabled={!pick} onClick={() => {
          const option = options.find(item => key(item.zone) === pick);
          if (option) setZones([...zones, option.zone]);
          setPick('');
        }}>Añadir</button>
      </div>}
      {full && <p className={styles.muted}>¿Necesitas más zonas? El plan {nextPlan(plan.id).name} amplía la cobertura.
        {onPlans && <>{' '}<button type="button" className={styles.textButton} onClick={onPlans}>Ver planes</button></>}</p>}
      <button type="button" className={styles.primary} disabled={!changed || account.busy}
        onClick={() => void account.savePreferences({zones: [...zones, ...others]}).then(ok => {if (ok) onSaved?.();})}>Guardar zona</button>
    </div>
  );
}

export function RadarAccountPanel({account, info, onPlans}: {account: Account; info: RadarCatalogInfo | null; onPlans: () => void}) {
  const data = account.account;
  if (!data) return null;
  const plan = account.plan;
  return (
    <section className={styles.workspacePanel} aria-labelledby="account-title">
      <header className={styles.pageHeader}>
        <div><p className={styles.kicker}>Mi cuenta</p><h1 id="account-title">{data.email}</h1>
          <p>Plan {plan.name}{data.subscribedPlan !== 'gratis' ? ` · ${STATUS_LABEL[data.status]}` : ''}
            {data.periodEnd && data.subscribedPlan !== 'gratis' ? ` · ${data.status === 'cancelada' ? 'activo hasta' : data.status === 'prueba' ? 'prueba hasta' : 'renueva el'} ${formatDate(data.periodEnd.slice(0, 10))}` : ''}</p></div>
        <div className={styles.actions}>
          <button type="button" className={styles.primary} onClick={onPlans}>{plan.id === 'equipo' ? 'Ver planes' : 'Mejorar plan'}</button>
          {data.hasBilling && <button type="button" className={styles.ghost} disabled={account.busy} onClick={() => void account.portal()}>Facturación y facturas</button>}
          <button type="button" className={styles.ghost} onClick={() => void account.signOut()}>Cerrar sesión</button>
        </div>
      </header>
      {data.status === 'impago' && <p className={styles.status} role="alert">Hay un pago pendiente. Actualiza la tarjeta en Facturación para no perder tu plan.</p>}
      <div className={styles.accountGrid}>
        <section className={styles.accountCard}>
          <h2>Tu zona</h2>
          <ZoneEditor account={account} info={info} onPlans={onPlans} />
        </section>
        <section className={styles.accountCard}>
          <h2>Avisos por correo</h2>
          <p className={styles.muted}>Te avisamos cuando cambia algo en tu cartera o aparece una operación que encaja con tus búsquedas guardadas (las que tengan avisos activos).</p>
          <div className={styles.radioList} role="radiogroup" aria-label="Frecuencia de avisos">
            {ALERT_FREQUENCIES.filter(frequency => plan.alerts.includes(frequency)).map((frequency: AlertFrequency) => (
              <label key={frequency}>
                <input type="radio" name="alertFrequency" checked={data.alertFrequency === frequency} disabled={account.busy}
                  onChange={() => void account.savePreferences({alertFrequency: frequency})} />
                <span>{ALERT_LABEL[frequency]}</span>
              </label>
            ))}
          </div>
          {data.lastDigestAt && <p className={styles.muted}>Último resumen enviado {relativeDate(data.lastDigestAt.slice(0, 10))}.</p>}
        </section>
        <section className={styles.accountCard}>
          <h2>Acceso</h2>
          <p className={styles.muted}>Entras como {data.email}. Puedes entrar con contraseña{GOOGLE_ENABLED ? ' o con Google' : ''}.</p>
          <a className={styles.ghost} href="/cuenta/contrasena?next=/cuenta">Cambiar o crear contraseña</a>
        </section>
        <TeamCard account={account} onPlans={onPlans} />
        <section className={styles.accountCard}>
          <h2>Lo que incluye tu plan</h2>
          <ul className={styles.bullets}>{plan.features.map(feature => <li key={feature}>{feature}</li>)}</ul>
        </section>
      </div>
      {(account.error || account.message) && <p className={styles.status} role={account.error ? 'alert' : 'status'}>{account.error || account.message}</p>}
    </section>
  );
}

/** Equipo: el titular invita y quita personas; un miembro ve de quién es el plan y puede salir. */
function TeamCard({account, onPlans}: {account: Account; onPlans: () => void}) {
  const [email, setEmail] = useState('');
  const team = account.team;
  if (!team) return null;
  if (team.memberOf) return (
    <section className={styles.accountCard}>
      <h2>Equipo</h2>
      <p className={styles.muted}>Usas el plan del equipo de {team.memberOf}. Tu cartera, tus búsquedas y tus avisos son solo tuyos.</p>
      <button type="button" className={styles.ghost} disabled={account.busy}
        onClick={() => {if (window.confirm('¿Salir del equipo? Volverás a tu propio plan.')) void account.leaveTeam();}}>Salir del equipo</button>
    </section>
  );
  if (!team.canManage) return (
    <section className={styles.accountCard}>
      <h2>Equipo</h2>
      <p className={styles.muted}>Con el plan Equipo hasta 5 personas usan el radar con la misma suscripción, cada una con su cartera y sus avisos.</p>
      {team.members.length > 0 && <>
        <p className={styles.muted}>Tu plan ya no incluye equipo. Estas personas siguen apuntadas; puedes quitarlas.</p>
        <ul className={styles.memberList}>
          {team.members.map(member => <li key={member.email}>
            <span>{member.email}</span>
            <button type="button" className={styles.textButton} disabled={account.busy}
              onClick={() => {if (window.confirm(`¿Quitar a ${member.email} del equipo?`)) void account.removeMember(member.email);}}>Quitar</button>
          </li>)}
        </ul>
      </>}
      <button type="button" className={styles.ghost} onClick={onPlans}>Ver plan Equipo</button>
    </section>
  );
  const free = team.seats - 1 - team.members.length;
  return (
    <section className={styles.accountCard}>
      <h2>Equipo</h2>
      <p className={styles.muted}>Tu plan incluye {team.seats} usuarios: tú y {team.seats - 1} más. Cada persona tiene su propia cartera, búsquedas y avisos.
        Invítala con su correo: cuando entre o cree su cuenta con él, tendrá tu plan.</p>
      {team.members.length > 0 && <ul className={styles.memberList}>
        {team.members.map(member => <li key={member.email}>
          <span>{member.email} <small className={styles.muted}>{member.joined ? '· en el equipo' : '· invitación pendiente'}</small></span>
          <button type="button" className={styles.textButton} disabled={account.busy}
            onClick={() => {if (window.confirm(`¿Quitar a ${member.email} del equipo?`)) void account.removeMember(member.email);}}>Quitar</button>
        </li>)}
      </ul>}
      {free > 0 ? <form className={styles.inviteForm} onSubmit={event => {
        event.preventDefault();
        void account.inviteMember(email).then(ok => {if (ok) setEmail('');});
      }}>
        <input type="email" required maxLength={254} placeholder="correo@empresa.es" aria-label="Correo de la persona a invitar"
          value={email} onChange={event => setEmail(event.target.value)} />
        <button type="submit" className={styles.primary} disabled={account.busy || !email.trim()}>Invitar</button>
      </form> : <p className={styles.muted}>Equipo completo. Quita a alguien para invitar a otra persona.</p>}
    </section>
  );
}

type AlertRow = {
  id: number; change: string; type: string; reason: string; createdAt: string; sentAt: string | null; read: boolean;
  opportunity: {id: string; title: string; municipality: string | null; province: string | null; phase: string; milestone: string | null; milestoneDate: string | null};
};

export function RadarAlerts({account, onOpen, onPlans}: {account: Account; onOpen: (id: string) => void; onPlans: () => void}) {
  const [alerts, setAlerts] = useState<AlertRow[] | null>(null);
  const [error, setError] = useState('');
  const signedIn = Boolean(account.account);
  useEffect(() => {
    if (!signedIn) return;
    const controller = new AbortController();
    void radarFetch('/api/radar/avisos', {signal: controller.signal})
      .then(response => response.ok ? response.json() as Promise<AlertRow[]> : Promise.reject())
      .then(setAlerts)
      .catch(() => {if (!controller.signal.aborted) setError('No se pudieron cargar los avisos.');});
    return () => controller.abort();
  }, [signedIn]);
  async function markRead(ids: number[] | null) {
    await radarFetch('/api/radar/avisos', {method: 'POST', body: JSON.stringify({ids})});
    setAlerts(current => current?.map(alert => !ids || ids.includes(alert.id) ? {...alert, read: true} : alert) || null);
    void account.reload();
  }
  const unread = alerts?.filter(alert => !alert.read).length || 0;
  const plan = account.plan;
  return (
    <section className={styles.workspacePanel} aria-labelledby="alerts-title">
      <header className={styles.pageHeader}>
        <div><p className={styles.kicker}>Avisos</p><h1 id="alerts-title">Lo que ha cambiado</h1>
          <p>Cambios detectados en tu cartera y en tus búsquedas guardadas. El radar se actualiza cada hora.</p></div>
        {unread > 0 && <button type="button" className={styles.ghost} onClick={() => void markRead(null)}>Marcar todo como leído</button>}
      </header>
      {!account.ready ? <p className={styles.contextLine}>Cargando avisos…</p>
        : !signedIn ? <div className={styles.empty}><h3>Entra para recibir avisos</h3><p>Guarda búsquedas o añade operaciones a tu cartera y te avisaremos de cada cambio.</p></div>
        : !plan.alerts.some(frequency => frequency !== 'nunca') ? <div className={styles.empty}>
          <h3>Activa los avisos por correo en tu cuenta</h3>
          <p>Con un plan de pago te avisamos de nuevas aprobaciones, avances de etapa y promotores identificados en tu zona.</p>
          <button type="button" className={styles.primary} onClick={onPlans}>Ver planes</button></div>
        : error ? <p className={styles.status} role="alert">{error}</p>
        : !alerts ? <p className={styles.contextLine}>Cargando avisos…</p>
        : !alerts.length ? <div className={styles.empty}><h3>Aún no hay avisos</h3>
          <p>Cuando cambie algo en tu cartera o aparezca una operación que encaje con tus búsquedas con avisos, lo verás aquí y te llegará por correo ({ALERT_LABEL[account.account!.alertFrequency].toLowerCase()}).</p></div>
        : <ol className={styles.alertList}>{alerts.map(alert => (
          <li key={alert.id} data-read={alert.read}>
            <span className={styles.changeTag}>{alert.change}</span>
            <button type="button" className={styles.alertTitle} onClick={() => {onOpen(alert.opportunity.id); if (!alert.read) void markRead([alert.id]);}}>{alert.opportunity.title}</button>
            <p>{[alert.opportunity.municipality, alert.opportunity.province].filter(Boolean).join(', ')} · {alert.opportunity.phase}
              {alert.opportunity.milestone && ` · ${alert.opportunity.milestone}`}{alert.opportunity.milestoneDate && ` (${formatDate(alert.opportunity.milestoneDate)})`}</p>
            <small>{alert.reason} · detectado {relativeDate(alert.createdAt.slice(0, 10))}{alert.sentAt ? ' · enviado por correo' : ''}</small>
          </li>
        ))}</ol>}
    </section>
  );
}

/** Búsquedas de partida que se ofrecen en los primeros pasos. */
const FIRST_SEARCHES: {id: string; name: string; hint: string; filters: Partial<RadarFilters>}[] = [
  {id: 'todo', name: 'Todas las novedades', hint: 'Cualquier operación con un hito nuevo', filters: {}},
  {id: 'residencial', name: 'Residencial · 100+ viviendas', hint: 'Operaciones residenciales grandes', filters: {use: 'Residencial', minHomes: '100', alcance: 'operaciones'}},
  {id: 'nuevos', name: 'Nuevos desarrollos', hint: 'Planes parciales y sectores nuevos', filters: {work: 'nuevo_desarrollo'}},
  {id: 'cambios', name: 'Locales a vivienda y cambios de uso', hint: 'Cambios de uso y transformación de locales', filters: {work: 'cambio_uso'}},
  {id: 'terminadas', name: 'Obra terminada y primera ocupación', hint: 'Edificios que acaban de terminarse', filters: {work: 'obra_terminada'}},
  {id: 'suelo', name: 'Suelo en gestión', hint: 'Reparcelaciones, juntas y urbanización', filters: {phase: 'Gestión', alcance: 'operaciones'}},
];

type FirstStep = 'zona' | 'busqueda' | 'equipo';
const STEP_TITLE: Record<FirstStep, string> = {zona: 'Elige tus municipios', busqueda: 'Crea tu primera búsqueda con avisos', equipo: 'Invita a tu equipo'};

/**
 * Primeros pasos tras un alta de pago: provincia (Profesional), primera
 * búsqueda con avisos y frecuencia de avisos, e invitaciones (Equipo). Al
 * terminar o cerrar se marca como hecho y no vuelve a aparecer.
 */
export function RadarFirstSteps({account, info, onClose}: {account: Account; info: RadarCatalogInfo | null; onClose: (finished: boolean) => void}) {
  const plan = account.plan;
  const data = account.account!;
  const [steps] = useState<FirstStep[]>(() => [
    ...(plan.zone.type !== 'nacional' ? ['zona' as const] : []),
    'busqueda' as const,
    ...(account.team?.canManage ? ['equipo' as const] : []),
  ]);
  const [index, setIndex] = useState(0);
  const step = steps[index];
  const myZones = data.zones.filter(zone => zoneFits(plan, zone)).slice(0, plan.zone.max);
  const [starter, setStarter] = useState(FIRST_SEARCHES[0].id);
  const [searchProvince, setSearchProvince] = useState('');
  const frequencies = plan.alerts.filter(frequency => frequency !== 'nunca');
  const [frequency, setFrequency] = useState<AlertFrequency>(data.alertFrequency !== 'nunca' ? data.alertFrequency
    : frequencies.includes('diaria') ? 'diaria' : frequencies[0] || 'nunca');
  const [working, setWorking] = useState(false);
  const zoneName = plan.zone.type !== 'nacional' ? myZones.map(zone => zoneLabel(zone, info)).join(', ') : searchProvince;
  const chosen = FIRST_SEARCHES.find(item => item.id === starter) || FIRST_SEARCHES[0];
  const defaultName = `${chosen.name}${zoneName ? ` · ${zoneName}` : ''}`.slice(0, 80);
  const [name, setName] = useState('');
  const alertsWithSearch = account.workspace.searches.filter(search => search.alerts !== false).length;

  const finish = async () => {
    setWorking(true);
    await account.finishFirstSteps();
    setWorking(false);
    onClose(true);
  };
  const next = () => index + 1 < steps.length ? setIndex(index + 1) : void finish();
  const run = async (task: () => Promise<boolean>) => {
    setWorking(true);
    const ok = await task();
    setWorking(false);
    if (ok) next();
  };

  return (
    <RadarDialog title={STEP_TITLE[step]} kicker={`Primeros pasos · ${index + 1} de ${steps.length}`}
      onClose={() => {void account.finishFirstSteps(); onClose(false);}}>
      <div className={styles.modalForm}>
        {index === 0 && <p>Tu plan {plan.name} ya está activo. Dejamos el radar listo en un minuto: luego puedes cambiarlo todo en Mi cuenta.</p>}

        {step === 'zona' && <>
          <ZoneEditor account={account} info={info} />
          {!info && <p className={styles.muted}>Cargando municipios…</p>}
          <button type="button" className={styles.primary} disabled={!myZones.length || working || account.busy} onClick={next}>Seguir</button>
        </>}

        {step === 'busqueda' && <>
          <p className={styles.muted}>Elige qué quieres vigilar{zoneName ? ` en ${zoneName}` : ''}. Cuando aparezca una operación nueva que encaje, te llegará un correo.</p>
          <div className={styles.radioList} role="radiogroup" aria-label="Qué vigilar">
            {FIRST_SEARCHES.map(item => <label key={item.id}>
              <input type="radio" name="firstSearch" checked={starter === item.id} onChange={() => {setStarter(item.id); setName('');}} />
              <span>{item.name}</span><small>{item.hint}</small>
            </label>)}
          </div>
          {plan.zone.type === 'nacional' && <label>Provincia (opcional)
            <select value={searchProvince} onChange={event => {setSearchProvince(event.target.value); setName('');}}>
              <option value="">Toda España</option>
              {(info?.provinces || []).map(item => <option key={item.name} value={item.name}>{item.name}</option>)}
            </select>
          </label>}
          <label>Nombre de la búsqueda
            <input value={name || defaultName} maxLength={80} onChange={event => setName(event.target.value)} required />
          </label>
          <div className={styles.radioList} role="radiogroup" aria-label="Frecuencia de avisos">
            {frequencies.map(item => <label key={item}>
              <input type="radio" name="firstFrequency" checked={frequency === item} onChange={() => setFrequency(item)} />
              <span>{ALERT_LABEL[item]}</span>
            </label>)}
          </div>
          {account.error && <p role="alert">{account.error}</p>}
          <div className={styles.actions}>
            <button type="button" className={styles.primary} disabled={working || account.busy || !(name || defaultName).trim()} onClick={() => void run(async () => {
              const filters: RadarFilters = {...EMPTY_FILTERS, ...chosen.filters, ...(searchProvince ? {province: searchProvince} : {})};
              const saved = await account.saveSearch({id: crypto.randomUUID(), name: (name || defaultName).trim(), filters, alerts: true});
              if (!saved) return false;
              return data.alertFrequency === frequency || account.savePreferences({alertFrequency: frequency});
            })}>Crear búsqueda y activar avisos</button>
            {alertsWithSearch > 0 && <button type="button" className={styles.ghost} disabled={working} onClick={() => void run(async () =>
              data.alertFrequency !== 'nunca' || account.savePreferences({alertFrequency: frequency}))}>Ya tengo búsquedas: solo activar avisos</button>}
          </div>
        </>}

        {step === 'equipo' && <>
          <TeamCard account={account} onPlans={() => undefined} />
          {(account.error || account.message) && <p className={styles.muted} role={account.error ? 'alert' : 'status'}>{account.error || account.message}</p>}
        </>}

        <div className={styles.actions}>
          {step !== 'busqueda' && step !== 'zona' && <button type="button" className={styles.primary} disabled={working} onClick={next}>
            {index + 1 < steps.length ? 'Seguir' : 'Terminar'}</button>}
          {step === 'busqueda' && <button type="button" className={styles.textButton} disabled={working} onClick={next}>Ahora no</button>}
        </div>
      </div>
    </RadarDialog>
  );
}
