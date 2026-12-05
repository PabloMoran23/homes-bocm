import {NextResponse} from 'next/server';
import {getViewer} from '@/lib/radar-server/account';
import {desbloquearFicha, desbloqueosDelMes, resumenDesbloqueos} from '@/lib/radar-server/ficha-desbloqueos';
import {loadProjectById} from '@/lib/load-project';
import {loadSigmaFichaBySlug} from '@/lib/load-sigma-ficha';
import {loadProyectoInfoExtra} from '@/lib/load-proyecto-info-extra';
import {
  CAMPOS_PAGO_VACIOS,
  recortarInvestigacion,
  SIN_BLOQUEOS,
  type FichaAccesoRespuesta,
  type FichaCamposPago,
  type FichaDesbloqueos,
  type FichaNivel,
} from '@/lib/ficha-acceso';
import type {ProyectoInfoExtra} from '@/lib/proyecto-info-extra';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

type Ficha = {info: ProyectoInfoExtra | null; campos: FichaCamposPago | null};

async function cargarFicha(id: string): Promise<Ficha | null> {
  const project = await loadProjectById(id);
  if (project) {
    const info = await loadProyectoInfoExtra(id, project.id, project.sigmaExpediente);
    return {
      info,
      campos: {promotor: project.promotor || null, numViviendas: project.numViviendas ?? null, supTotalM2: project.supTotalM2 ?? null},
    };
  }
  const ficha = await loadSigmaFichaBySlug(id);
  if (!ficha) return null;
  return {info: await loadProyectoInfoExtra(id, ficha.expedienteGrupo), campos: null};
}

function respuesta(ficha: Ficha, nivel: FichaNivel, extra: {pago: boolean; desbloqueada: boolean; desbloqueos: FichaDesbloqueos | null; error?: string}) {
  const recorte = ficha.info ? recortarInvestigacion(ficha.info, nivel) : {info: null, bloqueos: SIN_BLOQUEOS};
  const body: FichaAccesoRespuesta = {
    nivel,
    pago: extra.pago,
    desbloqueada: extra.desbloqueada,
    info: recorte.info,
    bloqueos: recorte.bloqueos,
    campos: nivel === 'completa' ? ficha.campos : ficha.campos ? CAMPOS_PAGO_VACIOS : null,
    desbloqueos: extra.desbloqueos,
    ...(extra.error ? {error: extra.error} : {}),
  };
  return NextResponse.json(body, {headers: {'cache-control': 'private, no-store'}});
}

/**
 * Nivel de la ficha para quien la consulta y, si lo pide, desbloqueo de una
 * ficha completa con el cupo mensual de la cuenta gratuita.
 */
export async function POST(request: Request) {
  if (request.headers.get('origin') && request.headers.get('origin') !== new URL(request.url).origin) {
    return NextResponse.json({error: 'Origen no permitido.'}, {status: 403});
  }
  const body = await request.json().catch(() => null) as {id?: unknown; desbloquear?: unknown} | null;
  const id = typeof body?.id === 'string' ? body.id.trim() : '';
  if (!id || id.length > 200) return NextResponse.json({error: 'Ficha no válida.'}, {status: 400});

  const [viewer, ficha] = await Promise.all([getViewer(request), cargarFicha(id)]);
  if (!ficha) return NextResponse.json({error: 'Ficha no encontrada.'}, {status: 404});

  if (!viewer.account) return respuesta(ficha, 'publico', {pago: false, desbloqueada: false, desbloqueos: null});
  if (viewer.plan.fullCards) return respuesta(ficha, 'completa', {pago: true, desbloqueada: false, desbloqueos: null});

  const userId = viewer.user!.id;
  try {
    if (body?.desbloquear === true) {
      const result = await desbloquearFicha(userId, id);
      const desbloqueos = resumenDesbloqueos(result.usados);
      if (!result.ok) return respuesta(ficha, 'cuenta', {pago: false, desbloqueada: false, desbloqueos, error: 'Ya has usado tus fichas completas de este mes.'});
      return respuesta(ficha, 'completa', {pago: false, desbloqueada: true, desbloqueos});
    }
    const estado = await desbloqueosDelMes(userId);
    const desbloqueada = estado.ids.includes(id);
    return respuesta(ficha, desbloqueada ? 'completa' : 'cuenta', {pago: false, desbloqueada, desbloqueos: resumenDesbloqueos(estado.usados)});
  } catch (error) {
    console.error('[ficha/acceso]', error);
    return respuesta(ficha, 'cuenta', {pago: false, desbloqueada: false, desbloqueos: null, error: 'No hemos podido comprobar tus fichas completas. Vuelve a probar en un momento.'});
  }
}
