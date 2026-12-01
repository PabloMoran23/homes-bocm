'use client';

import {authClient, useAuthUser} from '@/lib/auth/browser';

/**
 * Sesión del radar = sesión de la plataforma (Supabase Auth en cookies). Las
 * llamadas a /api/radar llevan la cookie; el servidor identifica al usuario.
 */
export function useRadarSession() {
  return useAuthUser();
}

export async function radarFetch(path: string, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  return fetch(path, {...init, headers, credentials: 'same-origin'});
}

export async function radarSignOut() {
  await authClient()?.auth.signOut();
}
