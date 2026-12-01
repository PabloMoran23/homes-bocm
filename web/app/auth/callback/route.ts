import {NextResponse} from 'next/server';
import {authServerClient} from '@/lib/auth/server';
import {safeNext} from '@/lib/auth/routes';

/** Vuelta del inicio de sesión con Google (OAuth con PKCE). */
export async function GET(request: Request) {
  const url = new URL(request.url);
  const code = url.searchParams.get('code');
  const next = safeNext(url.searchParams.get('next'));
  const client = await authServerClient();
  if (code && client) {
    const {error} = await client.auth.exchangeCodeForSession(code);
    if (!error) return NextResponse.redirect(new URL(next, url.origin));
  }
  const back = new URL('/entrar', url.origin);
  back.searchParams.set('next', next);
  back.searchParams.set('error', 'google');
  return NextResponse.redirect(back);
}
