'use client';

import {createContext, useContext, useEffect, useMemo, useState} from 'react';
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
};

const TierContext = createContext<Ctx | null>(null);

/** Cuenta y nivel del usuario en toda la plataforma. */
export function TierProvider({children}: {children: React.ReactNode}) {
  const {user, ready: authReady} = useAuthUser();
  const [plan, setPlan] = useState<{user: string; tier: TierId} | null>(null);
  const userId = user?.id ?? null;

  useEffect(() => {
    if (!userId) return;
    const controller = new AbortController();
    fetch('/api/radar/cuenta', {signal: controller.signal})
      .then(response => response.ok ? response.json() : null)
      .then((body: {account?: {plan?: TierId}} | null) => setPlan({user: userId, tier: body?.account?.plan || 'gratis'}))
      // Sin respuesta (red): se trata como gratis para que la barra no se quede vacía.
      .catch(error => {if (error?.name !== 'AbortError') setPlan({user: userId, tier: 'gratis'});});
    return () => controller.abort();
  }, [userId]);

  const tier: TierId = userId && plan?.user === userId ? plan.tier : 'gratis';
  const ready = authReady && (!userId || plan?.user === userId);
  const value = useMemo(() => ({user, ready, tier, paid: isPaidPlan(tier), limits: getTierLimits(tier)}), [user, ready, tier]);
  return <TierContext.Provider value={value}>{children}</TierContext.Provider>;
}

export function useTier() {
  const context = useContext(TierContext);
  if (!context) throw new Error('useTier debe usarse dentro de TierProvider');
  return context;
}
