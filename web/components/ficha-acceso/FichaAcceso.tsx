"use client";

import Link from "next/link";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { openAuth } from "@/components/auth/AuthModal";
import { useTier } from "@/components/TierProvider";
import { trackEvent } from "@/lib/analytics";
import { FICHA_PARAM } from "@/lib/auth/routes";
import {
  FICHA_DESBLOQUEOS_MES,
  hayBloqueos,
  hayBloqueosDePago,
  type FichaAccesoRespuesta,
  type FichaBloqueos,
  type FichaCamposPago,
  type FichaDesbloqueos,
  type FichaNivel,
} from "@/lib/ficha-acceso";
import type { ProyectoInfoExtra } from "@/lib/proyecto-info-extra";
import styles from "./FichaAcceso.module.css";

type Estado = {
  nivel: FichaNivel;
  info: ProyectoInfoExtra | null;
  bloqueos: FichaBloqueos;
  campos: FichaCamposPago | null;
  /** Campos de pago ocultos en fichas de boletín (solo etiquetas). */
  camposBloqueados: string[];
  desbloqueos: FichaDesbloqueos | null;
  desbloqueada: boolean;
  pago: boolean;
  /** Métricas del ayuntamiento con la ficha completa (null en la versión pública). */
  metric: FichaAccesoRespuesta["metric"];
  cargando: boolean;
  error: string | null;
};

type Ctx = Estado & {
  /** Desbloqueo en curso (el botón dice «Abriendo…»). */
  abriendo: boolean;
  /** Usa uno de los desbloqueos del mes en esta ficha. */
  desbloquear: (lugar: string) => Promise<void>;
};

const FichaContext = createContext<Ctx | null>(null);

/** Por defecto estable: un [] nuevo en cada render volvía a lanzar la petición en bucle. */
const SIN_CAMPOS: string[] = [];

/**
 * Nivel de acceso de la ficha. La página llega siempre en su versión pública
 * (la que indexa Google); con sesión, se pide al servidor la que corresponde.
 */
export function FichaAccesoProvider({
  projectId,
  info,
  bloqueos,
  camposBloqueados = SIN_CAMPOS,
  children,
}: {
  projectId: string;
  info: ProyectoInfoExtra | null;
  bloqueos: FichaBloqueos;
  camposBloqueados?: string[];
  children: React.ReactNode;
}) {
  const { user, ready } = useTier();
  const userId = user?.id ?? null;
  const publico = useMemo<Estado>(() => ({
    nivel: "publico", info, bloqueos, campos: null, camposBloqueados, desbloqueos: null,
    desbloqueada: false, pago: false, metric: null, cargando: false, error: null,
  }), [info, bloqueos, camposBloqueados]);
  const [remoto, setRemoto] = useState<{ user: string; estado: Estado } | null>(null);
  const [cargando, setCargando] = useState(false);
  const [abriendo, setAbriendo] = useState(false);
  // La respuesta se combina con lo que trae la página sin que eso vuelva a lanzar la petición.
  const pagina = useRef({ info, camposBloqueados });
  useEffect(() => { pagina.current = { info, camposBloqueados }; }, [info, camposBloqueados]);

  const aplicar = useCallback((body: FichaAccesoRespuesta, user: string) => {
    const { info, camposBloqueados } = pagina.current;
    setRemoto({
      user,
      estado: {
        nivel: body.nivel,
        info: body.info ?? info,
        bloqueos: body.bloqueos,
        campos: body.campos,
        camposBloqueados: body.nivel === "completa" ? [] : camposBloqueados,
        desbloqueos: body.desbloqueos,
        desbloqueada: body.desbloqueada,
        pago: body.pago,
        metric: body.metric ?? null,
        cargando: false,
        error: body.error ?? null,
      },
    });
  }, []);

  // Al volver del acceso con ?ficha=1, se limpia la URL (no se comparte con el parámetro).
  useEffect(() => {
    if (!userId) return;
    const url = new URL(window.location.href);
    if (!url.searchParams.has(FICHA_PARAM)) return;
    url.searchParams.delete(FICHA_PARAM);
    window.history.replaceState(window.history.state, '', `${url.pathname}${url.search}${url.hash}`);
  }, [userId]);

  useEffect(() => {
    if (!ready || !userId) return;
    const controller = new AbortController();
    queueMicrotask(() => setCargando(true));
    fetch("/api/ficha/acceso", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ id: projectId }),
      signal: controller.signal,
    })
      .then((response) => response.ok ? response.json() as Promise<FichaAccesoRespuesta> : Promise.reject(new Error(String(response.status))))
      .then((body) => aplicar(body, userId))
      .catch((failure) => {
        // Si falla (red, base saturada…), no se queda «cargando»: nivel de cuenta y aviso;
        // los botones siguen activos y al pulsarlos se vuelve a preguntar al servidor.
        if (controller.signal.aborted || (failure instanceof Error && failure.name === "AbortError")) return;
        setRemoto({ user: userId, estado: { ...publico, nivel: "cuenta", error: "No hemos podido comprobar tu acceso. Vuelve a probar en un momento." } });
      })
      .finally(() => { if (!controller.signal.aborted) setCargando(false); });
    return () => controller.abort();
  }, [ready, userId, projectId, aplicar, publico]);

  const desbloquear = useCallback(async (lugar: string) => {
    if (!userId) return;
    trackEvent("ficha_bloqueo_clic", { accion: "desbloquear", lugar });
    setAbriendo(true);
    try {
      const response = await fetch("/api/ficha/acceso", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ id: projectId, desbloquear: true }),
      });
      const body = await response.json().catch(() => null) as FichaAccesoRespuesta | null;
      if (!response.ok || !body || !body.nivel) throw new Error(body?.error || String(response.status));
      aplicar(body, userId);
      if (body.desbloqueada) trackEvent("ficha_desbloqueo", { usados: body.desbloqueos?.usados ?? 0 });
    } catch {
      setRemoto((current) => current ? { ...current, estado: { ...current.estado, error: "No se pudo abrir la ficha. Vuelve a probar." } } : current);
    } finally {
      setAbriendo(false);
    }
  }, [projectId, userId, aplicar]);

  const estado = remoto && remoto.user === userId ? remoto.estado : publico;
  // Con sesión, «cargando» hasta que llega su nivel: así ningún candado se da por visto antes de tiempo.
  const esperando = Boolean(userId) && (!ready || remoto?.user !== userId);
  const value = useMemo<Ctx>(() => ({ ...estado, cargando: cargando || abriendo || esperando, abriendo, desbloquear }),
    [estado, cargando, abriendo, esperando, desbloquear]);
  return <FichaContext.Provider value={value}>{children}</FichaContext.Provider>;
}

/** Acceso de la ficha; fuera del proveedor, la ficha se ve tal cual llega (completa). */
export function useFichaAcceso(): Ctx | null {
  return useContext(FichaContext);
}

/** La investigación que toca mostrar: la del nivel del visitante si hay proveedor. */
export function useFichaInfo(fallback: ProyectoInfoExtra | null): ProyectoInfoExtra | null {
  const ctx = useContext(FichaContext);
  return ctx ? ctx.info : fallback;
}

function urlFicha() {
  const url = new URL(window.location.href);
  url.searchParams.set(FICHA_PARAM, "1");
  return `${url.pathname}${url.search}${url.hash}`;
}

/** Páginas en las que ya se registró un candado visto (una vez por página, no por candado). */
const vistos = new Set<string>();

/** Registra que se ha visto un candado: solo si de verdad se pinta y con el nivel ya conocido. */
function useVistoUnaVez(nivel: FichaNivel, activo: boolean) {
  useEffect(() => {
    if (!activo) return;
    const pagina = window.location.pathname;
    if (vistos.has(pagina)) return;
    vistos.add(pagina);
    trackEvent("ficha_bloqueo_visto", { nivel });
  }, [activo, nivel]);
}

/** Texto de valor oculto: barras del ancho aproximado de un dato. */
export function ValorOculto({ ancho = 7 }: { ancho?: number }) {
  return <span className={styles.oculto} aria-label="Dato reservado" role="img">{"█".repeat(Math.max(3, Math.min(14, ancho)))}</span>;
}

/**
 * Llamada a la acción de un hueco. `tipo` dice qué hace falta: la cuenta
 * gratuita (cronología, prensa, relato) o un plan de pago (cifras, promotor…).
 */
export function FichaCandado({
  tipo,
  lugar,
  titulo,
  texto,
  compacto = false,
  sinCaja = false,
}: {
  tipo: "cuenta" | "pago";
  lugar: string;
  titulo: string;
  texto?: string;
  compacto?: boolean;
  /** Sin borde ni fondo propios (dentro de otra tarjeta). */
  sinCaja?: boolean;
}) {
  const ctx = useContext(FichaContext);
  const pinta = Boolean(ctx) && !ctx!.cargando && ctx!.nivel !== "completa" && !(tipo === "cuenta" && ctx!.nivel !== "publico");
  useVistoUnaVez(ctx?.nivel ?? "publico", pinta);
  if (!ctx) return null;
  const { nivel, desbloqueos, cargando, error } = ctx;
  if (nivel === "completa") return null;
  if (tipo === "cuenta" && nivel !== "publico") return null;

  const registrarse = () => {
    trackEvent("ficha_bloqueo_clic", { accion: "registro", lugar });
    openAuth(urlFicha());
  };
  const planes = () => trackEvent("ficha_bloqueo_clic", { accion: "planes", lugar });
  const quedan = desbloqueos?.restantes ?? FICHA_DESBLOQUEOS_MES;

  let acciones: React.ReactNode;
  let nota: React.ReactNode = null;
  if (nivel === "publico") {
    acciones = <>
      <button type="button" className={styles.primario} onClick={registrarse} disabled={cargando}>
        {tipo === "cuenta" ? "Crear cuenta gratis" : "Ver ficha completa gratis"}
      </button>
      <Link href="/planes" className={styles.secundario} onClick={planes}>Ver planes</Link>
    </>;
    nota = tipo === "pago"
      ? `Con tu cuenta gratuita abres ${FICHA_DESBLOQUEOS_MES} fichas completas al mes. Sin tarjeta.`
      : "Gratis y sin tarjeta.";
  } else if (quedan > 0) {
    acciones = <>
      <button type="button" className={styles.primario} onClick={() => void ctx.desbloquear(lugar)} disabled={cargando}>
        {ctx.abriendo ? "Abriendo…" : "Ver ficha completa"}
      </button>
      <Link href="/planes" className={styles.secundario} onClick={planes}>Verlas todas con Profesional</Link>
    </>;
    nota = quedan === 1 ? "Te queda 1 ficha completa este mes." : `Te quedan ${quedan} fichas completas este mes.`;
  } else {
    acciones = <Link href="/planes" className={styles.primario} onClick={planes}>Probar Profesional 14 días gratis</Link>;
    nota = `Has usado tus ${FICHA_DESBLOQUEOS_MES} fichas completas de este mes. Con Profesional las ves todas, sin límite.`;
  }

  return (
    <div className={[styles.candado, compacto ? styles.compacto : "", sinCaja ? styles.sinCaja : ""].filter(Boolean).join(" ")} data-lugar={lugar}>
      <div className={styles.candadoTexto}>
        <p className={styles.candadoTitulo}><CandadoIcono /> {titulo}</p>
        {texto ? <p className={styles.candadoCuerpo}>{texto}</p> : null}
      </div>
      <div className={styles.acciones}>{acciones}</div>
      {nota ? <p className={styles.nota}>{nota}</p> : null}
      {error ? <p className={styles.error} role="alert">{error}</p> : null}
    </div>
  );
}

/**
 * Aviso discreto en una línea (sin caja), para no llenar la ficha de candados:
 * la llamada principal a la ficha completa vive en la columna lateral.
 */
export function FichaNota({ tipo, lugar, texto }: { tipo: "cuenta" | "pago"; lugar: string; texto: string }) {
  const ctx = useContext(FichaContext);
  if (!ctx || ctx.nivel === "completa") return null;
  if (tipo === "cuenta" && ctx.nivel !== "publico") return null;
  const quedan = ctx.desbloqueos?.restantes ?? FICHA_DESBLOQUEOS_MES;
  let accion: React.ReactNode;
  if (ctx.nivel === "publico") {
    accion = <button type="button" className={styles.notaAccion} disabled={ctx.cargando}
      onClick={() => { trackEvent("ficha_bloqueo_clic", { accion: "registro", lugar }); openAuth(urlFicha()); }}>
      {tipo === "cuenta" ? "Crea tu cuenta gratis" : "Gratis con tu cuenta"}
    </button>;
  } else if (quedan > 0) {
    accion = <button type="button" className={styles.notaAccion} disabled={ctx.cargando} onClick={() => void ctx.desbloquear(lugar)}>
      {ctx.abriendo ? "Abriendo…" : "Abrir la ficha completa"}
    </button>;
  } else {
    accion = <Link href="/planes" className={styles.notaAccion} onClick={() => trackEvent("ficha_bloqueo_clic", { accion: "planes", lugar })}>Ver planes</Link>;
  }
  return <p className={styles.notaLinea} data-lugar={lugar}><CandadoIcono /> <span>{texto}</span> {accion}</p>;
}

function CandadoIcono() {
  return <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="4" y="11" width="16" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></svg>;
}

/** Filas de un bloque oculto: la etiqueta se ve, el valor no. */
export function DatosOcultos({ etiquetas }: { etiquetas: string[] }) {
  if (!etiquetas.length) return null;
  return (
    <div aria-hidden="false">
      {etiquetas.map((etiqueta, index) => (
        <div key={`${index}-${etiqueta}`} className="research-datum border-b border-slate-100 py-3 last:border-0">
          <p className="text-xs font-medium text-slate-500">{etiqueta}</p>
          <p className="mt-1 text-sm leading-relaxed text-slate-900"><ValorOculto ancho={8 + (index * 5) % 7} /></p>
        </div>
      ))}
    </div>
  );
}

/** Aviso que encabeza la investigación cuando hay partes reservadas. */
export function FichaResumenAcceso({ lateral = false }: { lateral?: boolean }) {
  const ctx = useContext(FichaContext);
  if (!ctx || ctx.nivel === "completa" || !hayBloqueos(ctx.bloqueos)) {
    if (ctx?.nivel === "completa" && ctx.desbloqueada) {
      return <p className={styles.desbloqueada}>Ficha completa desbloqueada este mes.{" "}
        <Link href="/planes" onClick={() => trackEvent("ficha_bloqueo_clic", { accion: "planes", lugar: "desbloqueada" })}>Con Profesional las ves todas</Link></p>;
    }
    return null;
  }
  const b = ctx.bloqueos;
  const partes = [
    b.cifras.length || b.programa.length ? "cifras" : null,
    b.actores.length || b.chips.includes("promotor") ? "quién está detrás" : null,
    b.huecos ? "qué falta por confirmar" : null,
    b.analisis ? "análisis" : null,
    b.prensa ? "las noticias de prensa" : null,
  ].filter(Boolean) as string[];
  if (!partes.length) return null;
  const lista = partes.length > 1 ? `${partes.slice(0, -1).join(", ")} y ${partes.at(-1)}` : partes[0];
  return (
    <FichaCandado
      tipo={hayBloqueosDePago(b) ? "pago" : "cuenta"}
      lugar={lateral ? "lateral" : "cabecera"}
      titulo={lateral ? "Ficha completa" : "Esta ficha tiene más información"}
      texto={lateral ? `Incluye ${lista}, con la fuente oficial de cada dato.` : `${lista.charAt(0).toUpperCase()}${lista.slice(1)}, con la fuente oficial de cada dato.`}
      compacto={lateral}
      sinCaja={lateral}
    />
  );
}
