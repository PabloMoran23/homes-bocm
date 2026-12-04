'use client';

import {useEffect} from 'react';
import {EMAIL_ENTRY_KEY} from '@/lib/session-analytics';

/** Parámetros que añaden los correos de avisos a sus enlaces. */
export const EMAIL_LINK_PARAMS = ['via', 'a', 't'] as const;

/**
 * Llegada desde un enlace de los correos de avisos (?via=aviso[&a=<aviso>&t=<token>]):
 * deja la sesión de analítica con origen «correo», anota el clic del aviso y
 * limpia la URL para que no se comparta ni se cuente dos veces.
 */
export function EmailLinkTracker() {
  useEffect(() => {
    const url = new URL(window.location.href);
    if (url.searchParams.get('via') !== 'aviso') return;
    try { sessionStorage.setItem(EMAIL_ENTRY_KEY, '1'); } catch { /* La analítica también mira la URL. */ }
    const aviso = url.searchParams.get('a');
    const token = url.searchParams.get('t');
    if (aviso && token) {
      void fetch('/api/radar/avisos/clic', {
        method: 'POST', headers: {'Content-Type': 'application/json'}, keepalive: true,
        body: JSON.stringify({a: aviso, t: token}),
      }).catch(() => undefined);
    }
    // La analítica lee el origen al empezar la sesión; se limpia la URL justo después.
    const clean = () => {
      const current = new URL(window.location.href);
      EMAIL_LINK_PARAMS.forEach(key => current.searchParams.delete(key));
      try { sessionStorage.removeItem(EMAIL_ENTRY_KEY); } catch { /* Nada que limpiar. */ }
      window.history.replaceState(window.history.state, '', current);
    };
    const timer = window.setTimeout(clean, 1500);
    return () => window.clearTimeout(timer);
  }, []);
  return null;
}
