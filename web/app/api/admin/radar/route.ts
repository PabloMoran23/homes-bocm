import {adminRpc} from '@/lib/radar-server/admin';
import {isAdmin} from '@/lib/radar-server/admin-panel';
import {RADAR_PLAN_IDS} from '@/lib/radar-plans';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const ERRORS: Record<string, string> = {
  tiene_suscripcion: 'Tiene una suscripción de Stripe en curso: cámbiala o cancélala en Stripe.',
  fecha_pasada: 'La fecha de fin ya ha pasado.',
  sin_cuenta: 'Esa cuenta no existe.',
  plan_invalido: 'Plan no válido.',
};

/** Da un plan o acceso de cortesía. Body: {userId, plan, hasta?: 'AAAA-MM-DD', nota?}. */
export async function POST(request: Request) {
  if (!(await isAdmin())) return Response.json({error: 'No autorizado'}, {status: 401});
  const body = await request.json().catch(() => null) as {userId?: unknown; plan?: unknown; hasta?: unknown; nota?: unknown} | null;
  const userId = typeof body?.userId === 'string' && UUID.test(body.userId) ? body.userId : null;
  const plan = typeof body?.plan === 'string' && (RADAR_PLAN_IDS as readonly string[]).includes(body.plan) ? body.plan : null;
  const hasta = typeof body?.hasta === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(body.hasta) ? `${body.hasta}T23:59:59+01:00` : null;
  if (!userId || !plan || (body?.hasta && !hasta)) return Response.json({error: 'Datos no válidos.'}, {status: 400});
  const nota = typeof body?.nota === 'string' ? body.nota.slice(0, 300) : '';
  try {
    await adminRpc('radar_admin_plan', {p_user: userId, p_plan: plan, p_hasta: plan === 'gratis' ? null : hasta, p_nota: nota});
    return Response.json({ok: true});
  } catch (error) {
    const message = error instanceof Error ? error.message : '';
    const code = Object.keys(ERRORS).find(key => message.includes(key));
    if (code) return Response.json({error: ERRORS[code]}, {status: 409});
    console.error('[admin radar plan]', error);
    return Response.json({error: 'No se pudo cambiar el plan.'}, {status: 500});
  }
}
