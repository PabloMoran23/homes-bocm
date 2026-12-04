'use client';

import {useEffect} from 'react';

/** Parámetros que añaden los correos de avisos a sus enlaces. */
export const EMAIL_LINK_PARAMS = ['via', 'a', 't'] as const;

/**
 * Llegada desde un enlace de los correos de avisos (?via=aviso[&a=<aviso>&t=<firma>]).
 * La analítica propia lee el origen «correo» de la URL al empezar la sesión
 * (su efecto corre antes que este). Aquí se anota el clic del aviso, solo con
 * señal de persona (los escáneres de enlaces de algunos buzones ejecutan
 * JavaScript), y se limpia la URL para que no se comparta ni se cuente dos veces.
 */
export function EmailLinkTracker() {
  useEffect(() => {
    const url = new URL(window.location.href);
    if (url.searchParams.get('via') !== 'aviso') return;
    const aviso = url.searchParams.get('a');
    const token = url.searchParams.get('t');
    const clean = new URL(url);
    EMAIL_LINK_PARAMS.forEach(key => clean.searchParams.delete(key));
    // Se limpia en la siguiente vuelta: la analítica ya ha leído la URL.
    const cleanTimer = window.setTimeout(() => {
      const current = new URL(window.location.href);
      EMAIL_LINK_PARAMS.forEach(key => current.searchParams.delete(key));
      window.history.replaceState(window.history.state, '', current);
    }, 0);
    if (!aviso || !token || navigator.webdriver) return () => window.clearTimeout(cleanTimer);

    let sent = false;
    const events = ['pointerdown', 'keydown', 'scroll', 'touchstart'] as const;
    const send = () => {
      if (sent || document.visibilityState !== 'visible') return;
      sent = true;
      stop();
      void fetch('/api/radar/avisos/clic', {
        method: 'POST', headers: {'Content-Type': 'application/json'}, keepalive: true,
        body: JSON.stringify({a: aviso, t: token}),
      }).catch(() => undefined);
    };
    // Una interacción, o unos segundos con la pestaña a la vista.
    const visibleTimer = window.setTimeout(send, 4000);
    const stop = () => {
      window.clearTimeout(visibleTimer);
      events.forEach(name => window.removeEventListener(name, send));
    };
    events.forEach(name => window.addEventListener(name, send, {passive: true, once: true}));
    return () => { window.clearTimeout(cleanTimer); stop(); };
  }, []);
  return null;
}
