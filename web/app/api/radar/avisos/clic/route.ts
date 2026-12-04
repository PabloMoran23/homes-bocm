import {adminRpc} from '@/lib/radar-server/admin';
import {verifyAviso} from '@/lib/radar-server/email-link';

export const runtime = 'nodejs';

/**
 * Anota que se ha abierto un aviso desde el correo (primer clic) y lo deja
 * leído. No pide sesión: el enlace lleva una firma propia de ese aviso.
 * Siempre responde 204, para no revelar si existe.
 */
export async function POST(request: Request) {
  const body = await request.json().catch(() => null) as {a?: unknown; t?: unknown} | null;
  const aviso = typeof body?.a === 'string' ? Number(body.a) : body?.a;
  if (typeof aviso === 'number' && Number.isSafeInteger(aviso) && aviso > 0 && typeof body?.t === 'string' && verifyAviso(aviso, body.t)) {
    await adminRpc('radar_aviso_clic', {p_aviso: aviso}).catch(error => console.error('[radar aviso clic]', error));
  }
  return new Response(null, {status: 204});
}
