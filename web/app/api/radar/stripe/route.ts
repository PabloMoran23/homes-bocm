import {handleWebhook} from '@/lib/radar-server/stripe';

export const runtime = 'nodejs';

/** Webhook de Stripe (producción). Requiere STRIPE_WEBHOOK_SECRET. */
export async function POST(request: Request) {
  const signature = request.headers.get('stripe-signature');
  if (!signature) return Response.json({error: 'Sin firma.'}, {status: 400});
  try {
    const type = await handleWebhook(await request.text(), signature);
    return Response.json({received: type});
  } catch (error) {
    console.error('[radar stripe webhook]', error);
    return Response.json({error: 'Webhook no válido.'}, {status: 400});
  }
}
