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
  // Cada paso por separado: si el cálculo falla, los resúmenes pendientes salen igual.
  const failure = (error: unknown) => {
    console.error('[radar cron avisos]', error);
    return {error: error instanceof Error ? error.message : 'Error'};
  };
  const computed = await computeAlerts().catch(failure);
  const sent = await deliverAlerts(appOrigin(request), force).catch(failure);
  const failed = 'error' in computed || (!Array.isArray(sent) && 'error' in sent);
  return Response.json({computed, sent}, {status: failed ? 500 : 200});
}
