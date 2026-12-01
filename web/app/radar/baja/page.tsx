import type {Metadata} from 'next';
import {redirect} from 'next/navigation';
import {accountsConfigured, adminRpc} from '@/lib/radar-server/admin';
import styles from '@/components/radar/RadarApp.module.css';

export const metadata: Metadata = {title: 'Avisos de Homes Radar', robots: {index: false, follow: false}};
export const dynamic = 'force-dynamic';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

async function unsubscribe(form: FormData) {
  'use server';
  const token = String(form.get('t') || '');
  let ok = false;
  if (UUID.test(token) && accountsConfigured()) ok = Boolean(await adminRpc<string | null>('radar_baja', {p_token: token}).catch(() => null));
  redirect(ok ? '/radar/baja?hecho=1' : '/radar/baja?error=1');
}

/**
 * Baja de avisos desde el correo. Pide confirmar con un botón: los filtros de
 * correo abren los enlaces y no deben dar de baja a nadie por sí solos.
 */
export default async function RadarUnsubscribe({searchParams}: {searchParams: Promise<{t?: string; hecho?: string; error?: string}>}) {
  const {t, hecho, error} = await searchParams;
  return (
    <div className={styles.app}>
      <div className={styles.empty}>
        {hecho ? <><h3>Has dejado de recibir avisos</h3><p>Puedes volver a activarlos cuando quieras desde Mi cuenta.</p></>
          : error || !t || !UUID.test(t) ? <><h3>Enlace no válido</h3><p>Puedes gestionar los avisos desde Mi cuenta en el radar.</p></>
          : <><h3>¿Dejar de recibir avisos de Homes Radar?</h3><p>No te enviaremos más resúmenes de cambios. Tu cuenta, búsquedas y cartera se conservan.</p>
            <form action={unsubscribe}><input type="hidden" name="t" value={t} /><button className={styles.primary}>Dejar de recibir avisos</button></form></>}
        <a href="/radar">Ir al radar</a>
      </div>
    </div>
  );
}
