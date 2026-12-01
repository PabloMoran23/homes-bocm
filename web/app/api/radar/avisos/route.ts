import {adminRpc} from '@/lib/radar-server/admin';
import {getViewer} from '@/lib/radar-server/account';
import {changeText, simulateDigest} from '@/lib/radar-server/alerts';
import {appOrigin} from '@/lib/radar-server/origin';

export const runtime = 'nodejs';

type Alert = {
  id: number; motivo: string; busqueda: string | null; creadoAt: string; enviadoAt: string | null; leidoAt: string | null;
  evento: {tipo: string; detalle: Record<string, unknown>; hechoFecha: string | null};
  tarjeta: {id: string; titulo: string; municipio: string | null; provincia: string | null; etapa: string; hito: string | null; hitoFecha: string | null} | null;
};

/** Centro de avisos de la cuenta. */
export async function GET(request: Request) {
  const viewer = await getViewer(request);
  if (!viewer.user) return Response.json({error: 'Inicia sesión para ver tus avisos.'}, {status: 401});
  const alerts = await adminRpc<Alert[]>('radar_avisos', {p_user: viewer.user.id, p_limite: 200});
  return Response.json(alerts.filter(alert => alert.tarjeta).map(alert => ({
    id: alert.id,
    change: changeText(alert.evento.tipo, alert.evento.detalle),
    type: alert.evento.tipo,
    reason: alert.motivo === 'cartera' ? 'En tu cartera' : `Búsqueda «${alert.busqueda || 'guardada'}»`,
    createdAt: alert.creadoAt,
    sentAt: alert.enviadoAt,
    read: Boolean(alert.leidoAt),
    opportunity: {
      id: alert.tarjeta!.id, title: alert.tarjeta!.titulo, municipality: alert.tarjeta!.municipio,
      province: alert.tarjeta!.provincia, phase: alert.tarjeta!.etapa, milestone: alert.tarjeta!.hito, milestoneDate: alert.tarjeta!.hitoFecha,
    },
  })));
}

/** Marca avisos como leídos (ids o todos). */
export async function POST(request: Request) {
  const viewer = await getViewer(request);
  if (!viewer.user) return Response.json({error: 'Inicia sesión.'}, {status: 401});
  const body = await request.json().catch(() => null) as {ids?: unknown; action?: string} | null;
  if (body?.action === 'simular') {
    // Solo en desarrollo y solo al correo de la propia cuenta.
    if (process.env.NODE_ENV === 'production' || !viewer.account) return Response.json({error: 'No disponible.'}, {status: 404});
    try {
      return Response.json(await simulateDigest(viewer.account, appOrigin(request)));
    } catch (error) {
      return Response.json({error: error instanceof Error ? error.message : 'Error'}, {status: 400});
    }
  }
  const ids = Array.isArray(body?.ids) ? body.ids.filter((id): id is number => Number.isSafeInteger(id)).slice(0, 500) : null;
  const read = await adminRpc<number>('radar_avisos_leer', {p_user: viewer.user.id, p_ids: ids});
  return Response.json({read});
}
