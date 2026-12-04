'use client';

import {createContext, useContext, useEffect, useMemo, useRef, useState} from 'react';
import type {User} from '@supabase/supabase-js';
import {useAuthUser} from '@/lib/auth/browser';
import {getTierLimits, type TierId} from '@/lib/tiers';
import {isPaidPlan} from '@/lib/radar-plans';

type Ctx = {
  /** Usuario con sesión (null si no ha entrado). */
  user: User | null;
  /** Ya se sabe si hay sesión y qué plan tiene. */
  ready: boolean;
  /** Plan efectivo de la cuenta (gratis sin sesión). */
  tier: TierId;
  paid: boolean;
  limits: ReturnType<typeof getTierLimits>;
  /** Avisos del radar sin leer (0 sin sesión). */
  unreadAlerts: number;
};

const UNREAD_EVENT = 'homes:avisos-sin-leer';
/** Al volver a la pestaña se refresca el contador si tiene más de 5 minutos. */
const UNREAD_STALE_MS = 5 * 60 * 1000;

/** Avisa a la cabecera de un contador nuevo (el radar lo sabe al cargar o leer avisos). */
export function announceUnreadAlerts(count: number) {
  if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent(UNREAD_EVENT, {detail: count}));
}

const TierContext = createContext<Ctx | null>(null);

/** Cuenta y nivel del usuario en toda la plataforma. */
export function TierProvider({children}: {children: React.ReactNode}) {
  const {user, ready: authReady} = useAuthUser();
  const [plan, setPlan] = useState<{user: string; tier: TierId; unread: number} | null>(null);
  const [focusTick, setFocusTick] = useState(0);
  // Última vez que el contador se supo al día (petición o aviso del radar); 0 = pidiendo.
  const freshAt = useRef(0);
  const userId = user?.id ?? null;

  useEffect(() => {
    if (!userId) return;
    const controller = new AbortController();
    freshAt.current = 0;
    fetch('/api/radar/resumen', {signal: controller.signal})
      .then(response => response.ok ? response.json() as Promise<{plan?: TierId; unreadAlerts?: number}> : Promise.reject(new Error(String(response.status))))
      .then(body => {
        freshAt.current = Date.now();
        setPlan({user: userId, tier: body.plan || 'gratis', unread: body.unreadAlerts || 0});
      })
      .catch(error => {
        if (error?.name === 'AbortError') return;
        freshAt.current = Date.now();
        // Un fallo al refrescar no cambia el plan ya conocido (un corte no baja a Gratis);
        // solo la primera carga sin respuesta se trata como gratis, para que la barra no se quede vacía.
        setPlan(current => current?.user === userId ? current : {user: userId, tier: 'gratis', unread: 0});
      });
    return () => controller.abort();
  }, [userId, focusTick]);

  // El radar publica el contador al cargar la cuenta o marcar avisos como leídos.
  useEffect(() => {
    const onUnread = (event: Event) => {
      const count = Number((event as CustomEvent).detail);
      if (!Number.isFinite(count)) return;
      if (freshAt.current) freshAt.current = Date.now();
      setPlan(current => current ? {...current, unread: Math.max(0, count)} : current);
    };
    window.addEventListener(UNREAD_EVENT, onUnread);
    return () => window.removeEventListener(UNREAD_EVENT, onUnread);
  }, []);

  // Pestaña que vuelve a primer plano tras un rato: contador al día sin sondear.
  useEffect(() => {
    if (!userId) return;
    const onVisible = () => {
      if (document.visibilityState === 'visible' && freshAt.current && Date.now() - freshAt.current > UNREAD_STALE_MS) setFocusTick(tick => tick + 1);
    };
    document.addEventListener('visibilitychange', onVisible);
    return () => document.removeEventListener('visibilitychange', onVisible);
  }, [userId]);

  const mine = Boolean(userId && plan?.user === userId);
  const tier: TierId = mine ? plan!.tier : 'gratis';
  const unreadAlerts = mine ? plan!.unread : 0;
  const ready = authReady && (!userId || mine);
  const value = useMemo(() => ({user, ready, tier, paid: isPaidPlan(tier), limits: getTierLimits(tier), unreadAlerts}), [user, ready, tier, unreadAlerts]);
  return <TierContext.Provider value={value}>{children}</TierContext.Provider>;
}

export function useTier() {
  const context = useContext(TierContext);
  if (!context) throw new Error('useTier debe usarse dentro de TierProvider');
  return context;
}
