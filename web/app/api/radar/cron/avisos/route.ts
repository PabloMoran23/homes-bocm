import {timingSafeEqual} from 'node:crypto';
import {computeAlerts, deliverAlerts} from '@/lib/radar-server/alerts';
import {appOrigin} from '@/lib/radar-server/origin';

export const runtime = 'nodejs';
export const maxDuration = 300;

function authorized(request: Request) {
  const secret = process.env.CRON_SECRET;
  const received = request.headers.get('authorization') || '';
  const expected = `Bearer ${secret}`;
  return Boolean(secret) && received.length === expected.length && timingSafeEqual(Buffer.from(received), Buffer.from(expected));
}

/**
 * Calcula los avisos de los eventos nuevos y envía los resúmenes que tocan.
 * Programar cada hora (Vercel cron) con Authorization: Bearer CRON_SECRET.
 * `?forzar=1` envía ya los avisos pendientes sin esperar a la frecuencia.
 */
export async function GET(request: Request) {
  if (!authorized(request)) return Response.json({error: 'No autorizado'}, {status: 401});
  const force = new URL(request.url).searchParams.get('forzar') === '1';
  try {
    const computed = await computeAlerts();
    const sent = await deliverAlerts(appOrigin(request), force);
    return Response.json({computed, sent});
  } catch (error) {
    console.error('[radar cron avisos]', error);
    return Response.json({error: error instanceof Error ? error.message : 'Error'}, {status: 500});
  }
}
