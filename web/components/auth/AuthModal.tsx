'use client';

import {useEffect, useState} from 'react';
import {usePathname} from 'next/navigation';
import {useAuthUser} from '@/lib/auth/browser';
import {isProtectedPath, reasonFor} from '@/lib/auth/routes';
import {AuthFlow} from './AuthForms';

const EVENT = 'homes:auth';
/** Lo que se deja ver una sección privada antes de pedir la cuenta. */
const PREVIEW_MS = 1000;

/** Abre el modal de acceso desde cualquier parte. `next`: adónde volver tras entrar (por defecto, la página actual). */
export function openAuth(next?: string) {
  window.dispatchEvent(new CustomEvent(EVENT, {detail: {next}}));
}

const here = () => `${window.location.pathname}${window.location.search}`;

/**
 * Modal de acceso; se monta una vez (en la barra superior).
 * - Abierto a mano (`openAuth`): se cierra con la X, Escape o pulsando fuera.
 * - En una sección privada sin sesión (mapa, Tu zona, radar, cuenta): la página
 *   se ve un segundo y el modal aparece encima, sin poder cerrarse; la X lleva
 *   a la portada.
 */
export function AuthModalHost() {
  const pathname = usePathname();
  const {user, ready} = useAuthUser();
  const [manual, setManual] = useState<string | null>(null);
  const [gateFor, setGateFor] = useState<string | null>(null);
  const [visible, setVisible] = useState(false);

  const locked = ready && !user && isProtectedPath(pathname || '/');
  const gated = locked && gateFor === pathname;
  const target = gated ? here() : user ? null : manual;

  useEffect(() => {
    const onOpen = (event: Event) => setManual((event as CustomEvent<{next?: string}>).detail?.next || here());
    window.addEventListener(EVENT, onOpen);
    return () => window.removeEventListener(EVENT, onOpen);
  }, []);

  // Al cambiar de página se cierra el modal manual; en las privadas, se abre tras la vista previa.
  useEffect(() => {
    queueMicrotask(() => setManual(null));
    if (!locked) return;
    const timer = window.setTimeout(() => setGateFor(pathname), PREVIEW_MS);
    return () => window.clearTimeout(timer);
  }, [pathname, locked]);

  const open = target !== null;

  // Aparición suave y bloqueo del scroll de la página.
  useEffect(() => {
    if (!open) {queueMicrotask(() => setVisible(false)); return;}
    const frame = requestAnimationFrame(() => setVisible(true));
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {cancelAnimationFrame(frame); document.body.style.overflow = overflow;};
  }, [open]);

  useEffect(() => {
    if (!open || gated) return;
    const onKey = (event: KeyboardEvent) => event.key === 'Escape' && setManual(null);
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [open, gated]);

  if (!open) return null;
  const close = gated ? () => window.location.assign('/') : () => setManual(null);

  // Estilo en línea: globals.css da `position: relative; z-index: 1` a los hijos directos de <body>.
  return (
    <div style={{position: 'fixed', zIndex: 1000, transition: 'opacity .35s ease, backdrop-filter .35s ease', opacity: visible ? 1 : 0}}
      className="inset-0 flex items-end justify-center bg-[rgba(24,36,38,.28)] backdrop-blur-[6px] sm:items-center sm:p-4"
      onMouseDown={event => !gated && event.target === event.currentTarget && setManual(null)}>
      <div role="dialog" aria-modal="true" aria-label="Inicia sesión o regístrate"
        style={{transition: 'transform .35s cubic-bezier(.2,.8,.2,1)', transform: visible ? 'none' : 'translateY(16px) scale(.98)'}}
        className="max-h-[92dvh] w-full overflow-y-auto rounded-t-3xl bg-[var(--portal-paper)] shadow-2xl sm:max-w-[440px] sm:rounded-3xl">
        <AuthFlow next={target} reason={reasonFor(target)} onClose={close} closeLabel={gated ? 'Volver a la portada' : 'Cerrar'} />
      </div>
    </div>
  );
}
