import {getViewer} from '@/lib/radar-server/account';
import {appOrigin} from '@/lib/radar-server/origin';
import {billingPortal, confirmCheckout, refreshSubscription, startPlan, stripeConfigured} from '@/lib/radar-server/stripe';
import {BILLING_INTERVALS, OPEN_ACCESS, isPaidPlan, type BillingInterval} from '@/lib/radar-plans';

export const runtime = 'nodejs';

export async function POST(request: Request) {
  if (!stripeConfigured()) return Response.json({error: 'Los pagos no están configurados en este entorno.'}, {status: 503});
  const viewer = await getViewer(request);
  if (!viewer.account) return Response.json({error: 'Inicia sesión para contratar un plan.'}, {status: 401});
  const body = await request.json().catch(() => null) as {action?: unknown; plan?: unknown; interval?: unknown; sessionId?: unknown} | null;
  const origin = appOrigin(request);
  try {
    if (body?.action === 'checkout') {
      if (typeof body.plan !== 'string' || !isPaidPlan(body.plan)) return Response.json({error: 'Plan no válido.'}, {status: 400});
      // Mientras el acceso abierto esté activo nadie paga: todos tienen ya el plan Equipo.
      if (OPEN_ACCESS) return Response.json({error: 'Los planes de pago se activarán muy pronto.'}, {status: 403});
      const interval: BillingInterval = BILLING_INTERVALS.includes(body.interval as BillingInterval) ? body.interval as BillingInterval : 'mensual';
      const result = await startPlan(viewer.account, body.plan, interval, origin);
      if ('error' in result) return Response.json({error: result.error}, {status: 409});
      return Response.json(result);
    }
    if (body?.action === 'confirm' && typeof body.sessionId === 'string' && /^cs_[A-Za-z0-9_]+$/.test(body.sessionId)) {
      await confirmCheckout(viewer.account, body.sessionId);
      return Response.json({ok: true});
    }
    if (body?.action === 'refresh') {
      await refreshSubscription(viewer.account);
      return Response.json({ok: true});
    }
    if (body?.action === 'portal') return Response.json({url: await billingPortal(viewer.account, origin)});
    return Response.json({error: 'Acción desconocida.'}, {status: 400});
  } catch (error) {
    console.error('[radar pago]', error);
    return Response.json({error: 'No se pudo completar la operación con Stripe.'}, {status: 502});
  }
}
