import 'server-only';

import {createClient, type SupabaseClient} from '@supabase/supabase-js';

/**
 * Cliente con clave de servicio para las funciones `public.radar_*` de cuentas,
 * que anon no puede ejecutar. Nunca se expone al navegador.
 */
let admin: SupabaseClient | null | undefined;

export function radarAdmin(): SupabaseClient {
  if (admin === undefined) {
    const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
    const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
    admin = url && key ? createClient(url, key, {
      auth: {persistSession: false, autoRefreshToken: false},
      global: {fetch: (input, init) => fetch(input, {...init, signal: init?.signal || AbortSignal.timeout(30_000)})},
    }) : null;
  }
  if (!admin) throw new RadarConfigError('Falta SUPABASE_SERVICE_ROLE_KEY en el entorno del servidor.');
  return admin;
}

export function accountsConfigured() {
  return Boolean(process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.SUPABASE_SERVICE_ROLE_KEY);
}

export class RadarConfigError extends Error {}

export async function adminRpc<T>(name: string, args?: Record<string, unknown>): Promise<T> {
  const {data, error} = await radarAdmin().rpc(name, args);
  if (error) throw new Error(`${name}: ${error.message}`);
  return data as T;
}
