import {adminRpc} from '@/lib/radar-server/admin';

export const runtime = 'nodejs';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/**
 * Anota que se ha abierto un aviso desde el correo (primer clic) y lo deja
 * leído. No pide sesión: se comprueba con el token de baja de la cuenta, que
 * viaja en el mismo correo. Siempre responde 204, para no revelar si existe.
 */
export async function POST(request: Request) {
  const body = await request.json().catch(() => null) as {a?: unknown; t?: unknown} | null;
  const aviso = typeof body?.a === 'string' ? Number(body.a) : body?.a;
  const token = body?.t;
  if (Number.isSafeInteger(aviso) && (aviso as number) > 0 && typeof token === 'string' && UUID.test(token)) {
    await adminRpc('radar_aviso_clic', {p_aviso: aviso, p_token: token}).catch(error => console.error('[radar aviso clic]', error));
  }
  return new Response(null, {status: 204});
}
