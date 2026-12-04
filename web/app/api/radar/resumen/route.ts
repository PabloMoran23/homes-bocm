import {getViewer} from '@/lib/radar-server/account';

export const runtime = 'nodejs';

/**
 * Plan y avisos sin leer para la cabecera: solo la cuenta (una consulta), sin el
 * espacio de trabajo que devuelve /api/radar/cuenta.
 */
export async function GET(request: Request) {
  const viewer = await getViewer(request);
  if (!viewer.user) return Response.json({error: 'Sin sesión.'}, {status: 401});
  return Response.json(
    {plan: viewer.plan.id, unreadAlerts: viewer.account?.avisosSinLeer ?? 0},
    {headers: {'Cache-Control': 'private, no-store'}},
  );
}
