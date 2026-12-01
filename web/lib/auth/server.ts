import 'server-only';

import {cookies} from 'next/headers';
import {createServerClient} from '@supabase/ssr';

/**
 * Cliente de Supabase Auth ligado a las cookies de la petición (páginas de
 * servidor y route handlers). La sesión vive en cookies httpOnly-compatibles
 * gestionadas por @supabase/ssr.
 */
export async function authServerClient() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !key) return null;
  const store = await cookies();
  return createServerClient(url, key, {
    cookies: {
      getAll: () => store.getAll(),
      setAll: list => {
        try {
          for (const {name, value, options} of list) store.set(name, value, options);
        } catch {
          // En componentes de servidor no se pueden escribir cookies: lo hace el middleware.
        }
      },
    },
  });
}

export type SessionUser = {id: string; email: string};

/** Usuario de la sesión, verificado (JWT firmado o consulta a Auth). */
export async function currentUser(): Promise<SessionUser | null> {
  const client = await authServerClient();
  if (!client) return null;
  const {data, error} = await client.auth.getClaims();
  const claims = data?.claims;
  if (error || !claims?.sub || typeof claims.email !== 'string' || !claims.email) return null;
  return {id: claims.sub, email: claims.email};
}
