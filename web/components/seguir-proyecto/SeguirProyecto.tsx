"use client";

import Link from "next/link";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { openAuth } from "@/components/auth/AuthModal";
import { radarFetch } from "@/components/radar/radarSession";
import { useAuthUser } from "@/lib/auth/browser";
import { SEGUIR_PARAM } from "@/lib/auth/routes";
import {
  SEGUIR_POSICIONES,
  barDismissed,
  dismissBar,
  seguirCopy,
  type SeguirCopy,
  type SeguirPosicion,
} from "@/lib/seguir-proyecto";
import { recordSeguirAlta, recordSeguirClic, recordSeguirVisto } from "@/lib/seguir-proyecto-analytics";
import "./seguir-proyecto.css";

/**
 * Seguir un proyecto = guardarlo en la cartera del radar de tu cuenta.
 * Sin sesión, el botón abre el acceso; al volver a la ficha (`?seguir=<posición>`)
 * se termina de guardar solo. Los avisos salen en el resumen de la cuenta.
 */

type Fallo = { mensaje: string; limite: boolean; posicion: SeguirPosicion } | null;

type SeguirContextValue = {
  copy: SeguirCopy;
  siguiendo: boolean;
  listo: boolean;
  busy: boolean;
  fallo: Fallo;
  confirmedPosition: SeguirPosicion | null;
  seguir: (posicion: SeguirPosicion) => void;
};

const SeguirContext = createContext<SeguirContextValue | null>(null);

function useSeguir() {
  const value = useContext(SeguirContext);
  if (!value) throw new Error("El botón de seguir tiene que ir dentro de su ficha.");
  return value;
}

/** URL de la ficha con `?seguir=<posición>`, para volver tras entrar o registrarse. */
function returnUrl(posicion: SeguirPosicion) {
  const url = new URL(window.location.href);
  url.searchParams.set(SEGUIR_PARAM, posicion);
  url.hash = "";
  return `${url.pathname}${url.search}`;
}

/** Lee y quita `?seguir=` de la barra de direcciones. */
function takePendingPosition(): SeguirPosicion | null {
  const url = new URL(window.location.href);
  const value = url.searchParams.get(SEGUIR_PARAM);
  if (value === null) return null;
  url.searchParams.delete(SEGUIR_PARAM);
  window.history.replaceState(window.history.state, "", `${url.pathname}${url.search}${url.hash}`);
  return (SEGUIR_POSICIONES as readonly string[]).includes(value) ? (value as SeguirPosicion) : "cabecera";
}

/**
 * La ficha no consulta la cuenta al cargar (la base tiene poca CPU): el botón
 * siempre se ofrece y `followItem` no toca un proyecto que ya estaba en la cartera.
 */
export function SeguirProyectoProvider({
  projectId,
  radarId,
  lugar,
  children,
}: {
  projectId: string;
  /** Id del proyecto en el radar (homes.proyecto.id; en Madrid, el expediente con barras). */
  radarId: string;
  lugar: string | null;
  children: ReactNode;
}) {
  // Siempre se sigue el proyecto (la cartera del radar), aunque esté cerrado.
  const copy = useMemo(() => seguirCopy("proyecto", lugar), [lugar]);
  const { user, ready } = useAuthUser();
  const userId = user?.id ?? null;
  const [siguiendo, setSiguiendo] = useState(false);
  const [busy, setBusy] = useState(false);
  const [fallo, setFallo] = useState<Fallo>(null);
  const [confirmedPosition, setConfirmedPosition] = useState<SeguirPosicion | null>(null);
  const [barHidden, setBarHidden] = useState(false);
  const pendingRef = useRef<SeguirPosicion | null | undefined>(undefined);
  const busyRef = useRef(false);

  useEffect(() => {
    if (barDismissed(projectId)) queueMicrotask(() => setBarHidden(true));
  }, [projectId]);

  const guardar = useCallback(async (posicion: SeguirPosicion) => {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    setFallo(null);
    try {
      const response = await radarFetch("/api/radar/cuenta", {
        method: "POST",
        body: JSON.stringify({ action: "followItem", id: radarId }),
        signal: AbortSignal.timeout(15_000),
      });
      if (response.status === 401) {
        // El navegador creía tener sesión, pero el servidor no la acepta (caducada).
        setFallo({ mensaje: "Tu sesión ha caducado. Vuelve a entrar para seguir el proyecto.", limite: false, posicion });
        return;
      }
      const body = await response.json().catch(() => null) as { error?: string; code?: string } | null;
      if (!response.ok) {
        setFallo({ mensaje: body?.error || "No hemos podido seguir el proyecto. Inténtalo de nuevo.", limite: body?.code === "plan_limit", posicion });
        return;
      }
      setSiguiendo(true);
      setConfirmedPosition(posicion);
      // Desde la barra, la confirmación sale en la propia barra.
      if (posicion !== "barra") setBarHidden(true);
      recordSeguirAlta(posicion, projectId);
    } catch {
      setFallo({ mensaje: "No hemos podido seguir el proyecto. Revisa tu conexión e inténtalo de nuevo.", limite: false, posicion });
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }, [projectId, radarId]);

  // Vuelta del acceso con `?seguir=`: se termina el alta una sola vez.
  useEffect(() => {
    if (!ready) return;
    if (pendingRef.current === undefined) pendingRef.current = takePendingPosition();
    const pending = pendingRef.current;
    if (!pending || !userId) return;
    pendingRef.current = null;
    void guardar(pending);
  }, [ready, userId, guardar]);

  const seguir = useCallback((posicion: SeguirPosicion) => {
    if (busyRef.current || !ready) return;
    recordSeguirClic(posicion);
    if (!userId) {
      openAuth(returnUrl(posicion));
      return;
    }
    void guardar(posicion);
  }, [guardar, ready, userId]);

  const value = useMemo<SeguirContextValue>(
    () => ({ copy, siguiendo, listo: ready, busy, fallo, confirmedPosition, seguir }),
    [busy, confirmedPosition, copy, fallo, ready, seguir, siguiendo],
  );

  function hideBar() {
    dismissBar(projectId);
    setBarHidden(true);
  }

  return (
    <SeguirContext.Provider value={value}>
      <div className={barHidden ? "seguir-proyecto-scope seguir-bar-off" : "seguir-proyecto-scope"}>
        {children}
        {barHidden ? null : <SeguirBarra onHide={hideBar} />}
      </div>
    </SeguirContext.Provider>
  );
}

function SeguirBarra({ onHide }: { onHide: () => void }) {
  const seguir = useSeguir();
  const ref = useOnScreen<HTMLDivElement>("barra");
  return (
    <div ref={ref} className="seguir-bar" role="region" aria-label={seguir.copy.barra}>
      {seguir.siguiendo && seguir.confirmedPosition === "barra" ? (
        <p role="status" className="min-w-0 flex-1 text-sm leading-snug text-[#344a40]">
          {seguir.copy.ya} <Link href="/radar" className={radarLink}>Ver en tu radar</Link>
        </p>
      ) : seguir.fallo?.posicion === "barra" ? (
        <p role="alert" className="min-w-0 flex-1 text-sm leading-snug text-[#98432a]">
          {seguir.fallo.mensaje}
          {seguir.fallo.limite ? <> <Link href="/planes" className={radarLink}>Ver planes</Link></> : null}
        </p>
      ) : (
        <button
          type="button"
          disabled={seguir.busy || !seguir.listo}
          className="inline-flex min-h-11 min-w-0 flex-1 items-center justify-center rounded-lg bg-[var(--portal-accent)] px-3 py-2 text-center text-sm font-semibold leading-tight text-white hover:bg-[var(--portal-accent-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--portal-ink)] disabled:cursor-wait disabled:opacity-65"
          onClick={() => seguir.seguir("barra")}
        >
          {seguir.busy ? "Guardando…" : seguir.copy.barra}
        </button>
      )}
      <button
        type="button"
        className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-lg text-[var(--portal-ink)] hover:bg-[var(--portal-paper-deep)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--portal-ink)]"
        aria-label="Cerrar el aviso"
        onClick={onHide}
      >
        <span aria-hidden="true">×</span>
      </button>
    </div>
  );
}

function useOnScreen<T extends HTMLElement>(position: SeguirPosicion) {
  const ref = useRef<T>(null);
  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    if (typeof IntersectionObserver === "undefined") {
      recordSeguirVisto(position);
      return;
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry?.isIntersecting) return;
      recordSeguirVisto(position);
      observer.disconnect();
    }, { threshold: 0.25 });
    observer.observe(node);
    return () => observer.disconnect();
  }, [position]);
  return ref;
}

const radarLink = "font-semibold underline decoration-[#596b5c] underline-offset-2 hover:text-[var(--portal-ink)]";

export function SeguirProyectoForm({ position }: { position: SeguirPosicion }) {
  const seguir = useSeguir();
  const headingId = useId();
  const seenRef = useOnScreen<HTMLElement>(position);
  const confirming = seguir.siguiendo && seguir.confirmedPosition === position;
  const already = seguir.siguiendo && !confirming;

  return (
    <section
      ref={seenRef}
      data-seguir-posicion={position}
      aria-labelledby={headingId}
      className={position === "pie" ? "mx-auto w-full max-w-6xl px-4 pb-16 sm:px-6" : "w-full"}
    >
      {already ? (
        <p role="status" className="rounded-xl border border-[#d9e0d2] bg-[#f7f3eb] px-3 py-2 text-sm text-[#344a40]">
          <span id={headingId}>{seguir.copy.ya}</span>{" "}
          <Link href="/radar" className={radarLink}>Ver en tu radar</Link>
        </p>
      ) : confirming ? (
        <div className={cardClass(position)} role="status">
          <h2 id={headingId} className="text-base font-semibold text-[var(--portal-ink)]">{seguir.copy.ya}</h2>
          <p className="mt-1 text-sm leading-relaxed text-[#52645c]">
            {seguir.copy.confirmacion}{" "}
            <Link href="/radar" className={radarLink}>Ver en tu radar</Link>
          </p>
        </div>
      ) : (
        <FollowButton headingId={headingId} position={position} />
      )}
    </section>
  );
}

function FollowButton({ position, headingId }: { position: SeguirPosicion; headingId: string }) {
  const seguir = useSeguir();
  const noteId = useId();
  const buttonLabel = position === "documentos" ? seguir.copy.botonDocumentos : seguir.copy.boton;
  const wide = position === "pie" || position === "cabecera";

  return (
    <div className={`${cardClass(position)}${position === "cabecera" ? " lg:grid lg:grid-cols-[minmax(0,1fr)_auto] lg:items-center lg:gap-10" : ""}`}>
      <div>
        <h2 id={headingId} className={position === "pie" ? "text-2xl font-semibold tracking-tight text-[var(--portal-ink)]" : position === "cabecera" ? "text-xl font-semibold tracking-tight text-[var(--portal-ink)]" : "text-base font-semibold text-[var(--portal-ink)]"}>
          {seguir.copy.titulo}
        </h2>
        <p className={wide ? "mt-2 max-w-xl text-sm leading-relaxed text-[#52645c]" : "mt-1 text-sm leading-snug text-[#52645c]"}>
          {seguir.copy.texto}
        </p>
      </div>
      <div className={position === "cabecera" ? "mt-4 lg:mt-0" : "mt-3"}>
        <button
          type="button"
          disabled={seguir.busy || !seguir.listo}
          aria-describedby={noteId}
          onClick={() => seguir.seguir(position)}
          className={`inline-flex min-h-11 items-center justify-center rounded-lg bg-[var(--portal-accent)] px-5 text-center text-sm font-semibold text-white hover:bg-[var(--portal-accent-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--portal-ink)] disabled:cursor-wait disabled:opacity-65${wide ? " w-full sm:w-auto" : " w-full"}`}
        >
          {seguir.busy ? "Guardando…" : buttonLabel}
        </button>
        <p id={noteId} className="mt-2 text-xs leading-relaxed text-[#596b5c]">
          {seguir.copy.legal}{" "}
          <Link href="/legal/privacidad" className="underline decoration-[#596b5c] underline-offset-2 hover:text-[var(--portal-ink)]">
            Privacidad
          </Link>
          .
        </p>
        {seguir.fallo?.posicion === position ? (
          <p role="alert" className="mt-2 text-sm leading-snug text-[#98432a]">
            {seguir.fallo.mensaje}
            {seguir.fallo.limite ? <> <Link href="/planes" className={radarLink}>Ver planes</Link></> : null}
          </p>
        ) : null}
      </div>
    </div>
  );
}

function cardClass(position: SeguirPosicion) {
  if (position === "pie") {
    return "rounded-2xl border border-[#d9e0d2] bg-[#edf0e7] p-5 text-[var(--portal-ink)] sm:p-8";
  }
  if (position === "barra") return "text-[var(--portal-ink)]";
  if (position === "cabecera") {
    return "rounded-xl border border-[#d9e0d2] bg-[#f7f3eb] p-5 text-[var(--portal-ink)] sm:px-8 sm:py-6";
  }
  return "rounded-xl border border-[#d9e0d2] bg-[#f7f3eb] p-3 text-[var(--portal-ink)] shadow-sm";
}

export function SeguirProyectoPie() {
  return <SeguirProyectoForm position="pie" />;
}

/**
 * Seguir el proyecto desde la columna lateral de la ficha. Cuenta como la
 * posición «cabecera»: sustituye a la caja que había bajo la cabecera.
 */
export function SeguirProyectoLateral() {
  const seguir = useSeguir();
  const ref = useOnScreen<HTMLDivElement>("cabecera");
  return (
    <div ref={ref} className="ficha-lateral-seguir">
      <p className="ficha-lateral-titulo">{seguir.copy.titulo}</p>
      <p className="ficha-lateral-texto">{seguir.copy.texto}</p>
      {seguir.siguiendo ? (
        <p role="status" className="mt-3 text-sm leading-snug text-[#344a40]">
          {seguir.copy.ya} <Link href="/radar" className={radarLink}>Ver en tu radar</Link>
        </p>
      ) : (
        <button
          type="button"
          disabled={seguir.busy || !seguir.listo}
          onClick={() => seguir.seguir("cabecera")}
          className="mt-3 inline-flex min-h-10 w-full items-center justify-center rounded-lg border border-[var(--portal-accent)] bg-white px-4 text-sm font-semibold text-[var(--portal-accent)] hover:bg-[var(--portal-accent-soft)] disabled:cursor-wait disabled:opacity-65"
        >
          {seguir.busy ? "Guardando…" : seguir.copy.boton}
        </button>
      )}
      {seguir.fallo?.posicion === "cabecera" ? (
        <p role="alert" className="mt-2 text-sm leading-snug text-[#98432a]">
          {seguir.fallo.mensaje}
          {seguir.fallo.limite ? <> <Link href="/planes" className={radarLink}>Ver planes</Link></> : null}
        </p>
      ) : null}
    </div>
  );
}
