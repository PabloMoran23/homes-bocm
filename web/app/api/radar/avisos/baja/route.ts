import {accountsConfigured, adminRpc} from '@/lib/radar-server/admin';

export const runtime = 'nodejs';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/**
 * Baja en un clic (RFC 8058): Gmail y otros clientes hacen POST a la URL de
 * List-Unsubscribe con `List-Unsubscribe=One-Click`. El GET de un filtro de
 * correo no da de baja; para eso está /radar/baja con su botón.
 */
export async function POST(request: Request) {
  const token = new URL(request.url).searchParams.get('t') || '';
  if (!UUID.test(token) || !accountsConfigured()) return new Response('Enlace no válido', {status: 400});
  const email = await adminRpc<string | null>('radar_baja', {p_token: token}).catch(() => null);
  return new Response(email ? 'Baja hecha' : 'Enlace no válido', {status: email ? 200 : 400});
}
