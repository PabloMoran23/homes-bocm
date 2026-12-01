'use client';

import {useEffect, useState} from 'react';
import {createBrowserClient} from '@supabase/ssr';
import type {SupabaseClient, User} from '@supabase/supabase-js';

let client: SupabaseClient | null | undefined;

/** Cliente de Supabase Auth del navegador. Comparte la sesión (cookies) con el servidor. */
export function authClient(): SupabaseClient | null {
  if (client !== undefined) return client;
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  client = url && key ? createBrowserClient(url, key) : null;
  return client;
}

/** Usuario con sesión en el navegador (se actualiza al entrar o salir). */
export function useAuthUser() {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const auth = authClient()?.auth;
    if (!auth) {
      queueMicrotask(() => setReady(true));
      return;
    }
    const {data: {subscription}} = auth.onAuthStateChange((_event, session) => {
      setUser(session?.user ?? null);
      setReady(true);
    });
    return () => subscription.unsubscribe();
  }, []);
  return {user, ready};
}

export async function signOut(redirectTo = '/') {
  await authClient()?.auth.signOut();
  window.location.assign(redirectTo);
}
