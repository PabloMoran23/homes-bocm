import {NextResponse} from 'next/server';
import {getViewer} from '@/lib/radar-server/account';
import {appOrigin} from '@/lib/radar-server/origin';
import {desbloquearFicha, desbloqueosDelMes, resumenDesbloqueos} from '@/lib/radar-server/ficha-desbloqueos';
import {loadProjectById} from '@/lib/load-project';
import {loadSigmaFichaBySlug} from '@/lib/load-sigma-ficha';
import {loadProyectoInfoExtra} from '@/lib/load-proyecto-info-extra';
import {getSigmaMetricForGrupo} from '@/lib/load-sigma-metrics';
import {
  CAMPOS_PAGO_VACIOS,
  hayBloqueosDePago,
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

/** `documentos`: tiene documentos oficiales, que también se abren con la ficha completa. */
type Ficha = {info: ProyectoInfoExtra | null; campos: FichaCamposPago | null; grupoSigma?: string; documentos: boolean};

async function cargarFicha(id: string): Promise<Ficha | null> {
  const project = await loadProjectById(id);
  if (project) {
    const info = await loadProyectoInfoExtra(id, project.id, project.sigmaExpediente);
    return {
      info,
      campos: {promotor: project.promotor || null, numViviendas: project.numViviendas ?? null, supTotalM2: project.supTotalM2 ?? null},
      documentos: Boolean(project.sigmaVisorNtiDocumentosTotal || project.sigmaVisorNtiDocumentosMuestra?.length || project.sigmaVisorDocumentacionUrls?.length),
    };
  }
  const ficha = await loadSigmaFichaBySlug(id);
  if (!ficha) return null;
  return {
    info: await loadProyectoInfoExtra(id, ficha.expedienteGrupo), campos: null, grupoSigma: ficha.expedienteGrupo,
    documentos: Boolean(ficha.ntiDocumentosTotal || ficha.ntiDocumentosMuestra?.length || ficha.documentacionUrls?.length),
  };
}

async function respuesta(ficha: Ficha, nivel: FichaNivel, extra: {pago: boolean; desbloqueada: boolean; desbloqueos: FichaDesbloqueos | null; error?: string}) {
  const recorte = ficha.info ? recortarInvestigacion(ficha.info, nivel) : {info: null, bloqueos: SIN_BLOQUEOS};
  const body: FichaAccesoRespuesta = {
    nivel,
    pago: extra.pago,
    desbloqueada: extra.desbloqueada,
    info: recorte.info,
    bloqueos: recorte.bloqueos,
    campos: nivel === 'completa' ? ficha.campos : ficha.campos ? CAMPOS_PAGO_VACIOS : null,
    desbloqueos: extra.desbloqueos,
    // Las métricas del ayuntamiento salen de la página pública si hay investigación: aquí vuelven con la ficha completa.
    metric: nivel === 'completa' && ficha.info && ficha.grupoSigma ? await getSigmaMetricForGrupo(ficha.grupoSigma).catch(() => null) : null,
    ...(extra.error ? {error: extra.error} : {}),
  };
  return NextResponse.json(body, {headers: {'cache-control': 'private, no-store'}});
}

/**
 * Nivel de la ficha para quien la consulta y, si lo pide, desbloqueo de una
 * ficha completa con el cupo mensual de la cuenta gratuita.
 */
export async function POST(request: Request) {
  // Solo desde la propia web: mismo origen y JSON (un formulario de otra web no puede imitarlo).
  const origin = request.headers.get('origin');
  if ((origin && origin !== appOrigin(request) && origin !== new URL(request.url).origin)
    || (!origin && request.headers.get('sec-fetch-site') === 'cross-site')) {
    return NextResponse.json({error: 'Origen no permitido.'}, {status: 403});
  }
  if (!request.headers.get('content-type')?.startsWith('application/json')) {
    return NextResponse.json({error: 'Consulta inválida.'}, {status: 415});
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
      // Una ficha sin nada reservado no gasta desbloqueos.
      const reservado = ficha.info ? hayBloqueosDePago(recortarInvestigacion(ficha.info, 'cuenta').bloqueos) : false;
      const camposReservados = Boolean(ficha.campos && (ficha.campos.promotor || ficha.campos.numViviendas != null || ficha.campos.supTotalM2 != null));
      if (!reservado && !camposReservados && !ficha.documentos) return respuesta(ficha, 'completa', {pago: false, desbloqueada: false, desbloqueos: null});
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
