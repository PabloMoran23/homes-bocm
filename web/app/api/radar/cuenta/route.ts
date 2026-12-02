import {accountsConfigured, adminRpc} from '@/lib/radar-server/admin';
import {getViewer, subscriptionPlan, validFrequency, validZones, type RadarAccount, type RadarViewer} from '@/lib/radar-server/account';
import {mailConfigured, sendRadarMail} from '@/lib/radar-server/mail';
import {teamInviteMail} from '@/lib/radar-server/emails';
import {mailOrigin} from '@/lib/radar-server/origin';
import {stripeConfigured} from '@/lib/radar-server/stripe';
import {validItem, validSearch, type RadarItem, type RadarSearch} from '@/lib/radar';
import {effectiveFrequency} from '@/lib/radar-plans';

export const runtime = 'nodejs';

type Workspace = {busquedas: (RadarSearch & {alerts: boolean})[]; items: RadarItem[]};
type TeamMember = {email: string; joined: boolean; invitedAt: string; joinedAt: string | null};

const EMAIL = /^[^\s@]{1,64}@[^\s@]{1,190}\.[a-z]{2,24}$/i;
const INVITE_ERROR: Record<string, string> = {
  repetido: 'Esa persona ya está en tu equipo.',
  lleno: 'Tu equipo ya está completo.',
  eres_tu: 'Ese es tu propio correo.',
  otro_equipo: 'Ese correo ya pertenece a otro equipo.',
  eres_miembro: 'Formas parte de otro equipo: solo su titular puede invitar.',
  limite: 'Has enviado demasiadas invitaciones hoy. Inténtalo mañana.',
};

/** Puede gestionar un equipo: su plan admite varios usuarios y no lo hereda de otro. */
/**
 * Puede invitar: paga un plan con varios usuarios (no vale el acceso abierto) y no
 * pertenece a otro equipo que siga activo.
 */
function teamOwner(viewer: RadarViewer, account = viewer.account!) {
  const inActiveTeam = Boolean(account.equipo) && subscriptionPlan(account.equipo!).users > 1;
  return subscriptionPlan(account).users > 1 && !inActiveTeam;
}

function publicAccount(viewer: RadarViewer, account: RadarAccount) {
  return {
    email: account.email,
    plan: viewer.plan.id,
    subscribedPlan: account.plan,
    status: account.estado,
    periodEnd: account.periodoFin,
    hasBilling: Boolean(account.stripeCustomerId),
    zones: account.zonas,
    alertFrequency: effectiveFrequency(viewer.plan, account.avisoFrecuencia),
    lastDigestAt: account.ultimoEnvioAt,
    unreadAlerts: account.avisosSinLeer,
    /** Ya pasó (o descartó) los primeros pasos tras el alta de pago. */
    firstStepsDone: Boolean((account as RadarAccount & {primerosPasosAt?: string | null}).primerosPasosAt),
  };
}

async function snapshot(viewer: RadarViewer, account = viewer.account!) {
  // Equipo que ya no está activo (el titular canceló o bajó de plan): se sale solo, para que
  // pueda contratar su propio plan o entrar en otro equipo.
  if (account.equipo && subscriptionPlan(account.equipo).users <= 1) {
    await adminRpc('radar_equipo_salir', {p_user: viewer.user!.id}).catch(() => undefined);
    account = {...account, equipo: null};
  }
  const owner = teamOwner(viewer, account);
  const [workspace, members] = await Promise.all([
    adminRpc<Workspace>('radar_espacio', {p_user: viewer.user!.id}),
    account.equipo ? Promise.resolve(null) : adminRpc<TeamMember[]>('radar_equipo', {p_user: viewer.user!.id}),
  ]);
  return {
    configured: {accounts: true, mail: mailConfigured(), payments: stripeConfigured()},
    account: publicAccount(viewer, account),
    team: {
      /** Titular del equipo del que forma parte, si lo hay. */
      memberOf: account.equipo && subscriptionPlan(account.equipo).users > 1 ? account.equipo.titularEmail : null,
      canManage: owner,
      seats: subscriptionPlan(account).users,
      members: members || [],
    },
    workspace: {
      searches: workspace.busquedas.flatMap(search => {
        const valid = validSearch(search);
        return valid ? [{...valid, alerts: search.alerts}] : [];
      }),
      items: workspace.items.filter(validItem),
    },
  };
}

export async function GET(request: Request) {
  if (!accountsConfigured()) {
    return Response.json({configured: {accounts: false, mail: mailConfigured(), payments: stripeConfigured()}, account: null, workspace: null});
  }
  const viewer = await getViewer(request);
  if (!viewer.account) return Response.json({configured: {accounts: true, mail: mailConfigured(), payments: stripeConfigured()}, account: null, workspace: null});
  return Response.json(await snapshot(viewer));
}

export async function POST(request: Request) {
  if (!accountsConfigured()) return Response.json({error: 'Las cuentas no están configuradas.'}, {status: 503});
  const viewer = await getViewer(request);
  if (!viewer.account || !viewer.user) return Response.json({error: 'Inicia sesión para continuar.'}, {status: 401});
  const body = await request.json().catch(() => null) as Record<string, unknown> | null;
  if (!body || typeof body.action !== 'string') return Response.json({error: 'Petición inválida.'}, {status: 400});
  const user = viewer.user.id;
  const limit = (message: string) => Response.json({error: message, code: 'plan_limit'}, {status: 403});

  try {
    switch (body.action) {
      case 'preferences': {
        const patch: Record<string, unknown> = {};
        if (body.zones !== undefined) {
          const zones = validZones(viewer.plan, body.zones);
          if (!zones) return limit(viewer.plan.zone.type === 'municipio'
            ? `Tu plan incluye hasta ${viewer.plan.zone.max} municipios (en Madrid capital, distritos).`
            : `Tu plan incluye hasta ${viewer.plan.zone.max} ${viewer.plan.zone.max === 1 ? 'provincia' : 'provincias'}.`);
          patch.zonas = zones;
        }
        if (body.alertFrequency !== undefined) {
          const frequency = validFrequency(viewer.plan, body.alertFrequency);
          if (!frequency) return limit('Esa frecuencia de avisos no está incluida en tu plan.');
          patch.avisoFrecuencia = frequency;
        }
        if (body.firstStepsDone === true) patch.primerosPasos = true;
        const account = await adminRpc<RadarAccount>('radar_cuenta_preferencias', {p_user: user, p: patch});
        return Response.json(await snapshot(viewer, account));
      }
      case 'saveSearch': {
        const search = validSearch(body.search);
        if (!search) return Response.json({error: 'Búsqueda inválida.'}, {status: 400});
        const alerts = (body.search as {alerts?: unknown}).alerts !== false;
        const ok = await adminRpc<boolean>('radar_busqueda_guardar', {p_user: user, p: {...search, alerts}, p_max: viewer.plan.maxSearches});
        if (!ok) return limit(`Tu plan permite ${viewer.plan.maxSearches} ${viewer.plan.maxSearches === 1 ? 'búsqueda guardada' : 'búsquedas guardadas'}.`);
        return Response.json(await snapshot(viewer));
      }
      case 'removeSearch': {
        if (typeof body.id !== 'string') return Response.json({error: 'Petición inválida.'}, {status: 400});
        await adminRpc('radar_busqueda_borrar', {p_user: user, p_id: body.id});
        return Response.json(await snapshot(viewer));
      }
      case 'saveItem': {
        if (!validItem(body.item)) return Response.json({error: 'Seguimiento inválido.'}, {status: 400});
        const ok = await adminRpc<boolean>('radar_seguimiento_guardar', {p_user: user, p: body.item, p_max: viewer.plan.maxPortfolio});
        if (!ok) return limit(`Tu plan permite ${viewer.plan.maxPortfolio} operaciones en cartera.`);
        return Response.json(await snapshot(viewer));
      }
      case 'followItem': {
        // «Seguir» desde la ficha: si ya está en la cartera no se toca (conserva etapa y notas).
        const id = typeof body.id === 'string' ? body.id.trim() : '';
        if (!id || id.length > 100) return Response.json({error: 'Petición inválida.'}, {status: 400});
        const workspace = await adminRpc<Workspace>('radar_espacio', {p_user: user});
        const already = workspace.items.some(item => item.opportunity_id === id);
        if (!already) {
          const ok = await adminRpc<boolean>('radar_seguimiento_guardar', {p_user: user, p: {opportunity_id: id, stage: 'Por revisar', note: ''}, p_max: viewer.plan.maxPortfolio});
          if (!ok) return limit(`Tu plan permite seguir ${viewer.plan.maxPortfolio} proyectos.`);
        }
        // Quien sigue un proyecto quiere enterarse: si tenía los avisos apagados, resumen semanal.
        if (viewer.account.avisoFrecuencia === 'nunca') {
          const frequency = validFrequency(viewer.plan, 'semanal');
          if (frequency) await adminRpc('radar_cuenta_preferencias', {p_user: user, p: {avisoFrecuencia: frequency}}).catch(error => console.error('[radar seguir] avisos', error));
        }
        return Response.json({ok: true, already});
      }
      case 'removeItem': {
        if (typeof body.id !== 'string') return Response.json({error: 'Petición inválida.'}, {status: 400});
        await adminRpc('radar_seguimiento_borrar', {p_user: user, p_id: body.id});
        return Response.json(await snapshot(viewer));
      }
      case 'inviteMember': {
        if (!teamOwner(viewer)) return limit('Los equipos están incluidos en el plan Equipo.');
        const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
        if (!EMAIL.test(email) || email.length > 254) return Response.json({error: 'Escribe un correo válido.'}, {status: 400});
        const result = await adminRpc<string>('radar_equipo_invitar', {p_user: user, p_email: email, p_max: viewer.plan.users - 1});
        if (result !== 'ok') return Response.json({error: INVITE_ERROR[result] || 'No se pudo invitar.', code: result === 'lleno' ? 'plan_limit' : undefined}, {status: 409});
        const link = new URL('/radar', mailOrigin(request)).toString();
        const sent = await sendRadarMail(teamInviteMail(email, viewer.account.email, link)).catch(error => {
          console.error('[radar equipo] invitación', error);
          return {delivered: false};
        });
        return Response.json({...await snapshot(viewer), invited: {email, mailed: sent.delivered}});
      }
      case 'removeMember': {
        // Quitar a alguien se puede siempre (aunque ya no tenga el plan Equipo): solo borra sus propias invitaciones.
        if (typeof body.email !== 'string') return Response.json({error: 'Petición inválida.'}, {status: 400});
        await adminRpc('radar_equipo_quitar', {p_user: user, p_email: body.email});
        return Response.json(await snapshot(viewer));
      }
      case 'leaveTeam': {
        await adminRpc('radar_equipo_salir', {p_user: user});
        return Response.json(await snapshot(await getViewer(request)));
      }
      default:
        return Response.json({error: 'Acción desconocida.'}, {status: 400});
    }
  } catch (error) {
    console.error('[radar cuenta]', error);
    return Response.json({error: 'No se pudo guardar. Inténtalo de nuevo.'}, {status: 503});
  }
}
