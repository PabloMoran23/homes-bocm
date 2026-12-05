'use client';

import {useEffect, useState} from 'react';
import {radarFetch, radarSignOut} from '@/components/radar/radarSession';
import {openAuth} from '@/components/auth/AuthModal';
import type {RadarCatalogInfo} from '@/lib/radar';
import {OPEN_ACCESS} from '@/lib/radar-plans';
import {RadarAccountPanel, RadarPlans} from '@/components/radar/RadarAccountViews';
import {useRadarAccount} from '@/components/radar/useRadarAccount';
import styles from '@/components/radar/RadarApp.module.css';

function useCatalogInfo() {
  const [info, setInfo] = useState<RadarCatalogInfo | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/radar', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({action: 'info'}), signal: controller.signal})
      .then(response => response.ok ? response.json() : null).then(setInfo).catch(() => {});
    return () => controller.abort();
  }, []);
  return info;
}

function OpenAccessNotice() {
  if (!OPEN_ACCESS) return null;
  return (
    <p className="mx-auto mb-4 max-w-5xl rounded-xl bg-[var(--portal-accent-soft)] px-4 py-3 text-sm leading-relaxed text-[var(--portal-accent)]">
      <strong>Periodo de pruebas:</strong> todas las funciones están abiertas sin coste para cualquier cuenta. Los planes de pago se activarán más adelante.
    </p>
  );
}

/**
 * Protección de datos: descargar todo lo que guardamos de la cuenta o
 * borrarla (cancela la suscripción, borra el radar y el acceso).
 */
function PrivacyPanel({email, hasSubscription, teamMembers}: {email: string; hasSubscription: boolean; teamMembers: number}) {
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const matches = typed.trim().toLowerCase() === email.toLowerCase();

  async function remove() {
    setBusy(true); setError('');
    try {
      const response = await radarFetch('/api/radar/privacidad', {method: 'DELETE', body: JSON.stringify({confirmacion: typed})});
      const body = await response.json().catch(() => null) as {error?: string} | null;
      if (!response.ok) throw new Error(body?.error || 'No se pudo borrar la cuenta.');
      await radarSignOut().catch(() => {});
      window.location.assign('/?cuenta=borrada');
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'No se pudo borrar la cuenta.');
      setBusy(false);
    }
  }

  return (
    <section className={`${styles.workspacePanel} mt-6`} aria-labelledby="privacy-title">
      <header className={styles.pageHeader}>
        <div><p className={styles.kicker}>Privacidad</p><h2 id="privacy-title">Tus datos</h2>
          <p>Descarga una copia de todo lo que guardamos de tu cuenta o bórrala definitivamente.</p></div>
      </header>
      <div className={styles.accountGrid}>
        <section className={styles.accountCard}>
          <h3>Descargar mis datos</h3>
          <p>Un archivo JSON con tu cuenta y plan, búsquedas guardadas, cartera con notas, avisos, correos enviados y equipo.</p>
          <a className={styles.ghost} href="/api/radar/privacidad" download>Descargar mis datos</a>
        </section>
        <section className={styles.accountCard}>
          <h3>Borrar mi cuenta</h3>
          {!open ? <>
            <p>Se borran tu cuenta, búsquedas, cartera y avisos, y ya no podrás entrar con este correo. No se puede deshacer.</p>
            <button type="button" className={styles.ghost} onClick={() => setOpen(true)}>Borrar mi cuenta…</button>
          </> : <form onSubmit={event => { event.preventDefault(); if (matches && !busy) void remove(); }}>
            <p role="alert"><strong>Esto no se puede deshacer.</strong></p>
            <ul className="my-2 list-disc pl-5 text-sm leading-relaxed">
              {hasSubscription && <li>Cancelaremos tu suscripción en el acto, sin reembolso del periodo en curso. Las facturas emitidas se conservan, como exige la ley.</li>}
              {teamMembers > 0 && <li>Las {teamMembers} personas de tu equipo perderán el plan Equipo y volverán a su propio plan.</li>}
              <li>Se borran tu cartera, notas, búsquedas guardadas, avisos y tu acceso.</li>
            </ul>
            <label><span>Escribe <strong>{email}</strong> para confirmar</span>
              <input type="email" autoComplete="off" value={typed} onChange={event => setTyped(event.target.value)} disabled={busy} />
            </label>
            {error && <p className={styles.formError} role="alert">{error}</p>}
            <div className={`${styles.actions} mt-3`}>
              <button type="submit" disabled={!matches || busy}
                style={{background: '#a12a1f', borderColor: '#a12a1f', color: '#fff', opacity: !matches || busy ? .45 : 1}}>
                {busy ? 'Borrando…' : 'Borrar mi cuenta definitivamente'}</button>
              <button type="button" className={styles.ghost} disabled={busy} onClick={() => { setOpen(false); setTyped(''); setError(''); }}>Cancelar</button>
            </div>
          </form>}
        </section>
      </div>
    </section>
  );
}

/** Cuenta de la plataforma: plan, zona, avisos, facturación y acceso. */
export function AccountPage() {
  const account = useRadarAccount();
  const info = useCatalogInfo();
  return (
    <div className={styles.app}>
      <OpenAccessNotice />
      {!account.ready ? <p className={styles.empty}>Cargando tu cuenta…</p>
        : account.account ? <>
          <RadarAccountPanel account={account} info={info} onPlans={() => window.location.assign('/planes')} />
          <PrivacyPanel email={account.account.email} hasSubscription={account.account.subscribedPlan !== 'gratis' && account.account.hasBilling && account.account.status !== 'cancelada'}
            teamMembers={account.team?.canManage ? account.team.members.length : 0} />
        </>
        : <div className={styles.empty}><h3>No hemos podido cargar tu cuenta</h3><p>{account.error || 'Vuelve a entrar.'}</p>{account.loadFailed ? <button type="button" className={styles.primary} onClick={() => void account.reload()}>Reintentar</button>
          : <a href="/entrar?next=/cuenta">Entrar</a>}</div>}
    </div>
  );
}

/** Planes de la plataforma (un solo sistema de niveles, cobrado con Stripe). */
export function PlansPage() {
  const account = useRadarAccount();
  return (
    <div className={styles.app}>
      <OpenAccessNotice />
      <RadarPlans account={account} onSignIn={next => openAuth(next || '/planes')} />
      {(account.error || account.message) && <p className={styles.status} role={account.error ? 'alert' : 'status'}>{account.error || account.message}</p>}
    </div>
  );
}
