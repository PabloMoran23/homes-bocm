"use client";

import type { ReactNode } from "react";
import { useFichaBloqueos } from "./ProyectoInfoExtraPanel";
import type { FichaBloqueos } from "@/lib/ficha-acceso";
import type { ProyectoInfoExtra } from "@/lib/proyecto-info-extra";

const TIPO_LABEL: Record<string, string> = {
  actuacion: "Actuación urbanística",
  planeamiento: "Planeamiento",
  modificacion_normativa: "Modificación del plan",
  documento: "Documento",
  subasta: "Subasta de suelo",
  tramite: "Trámite",
  anuncio: "Anuncio oficial",
};

const plural = (n: number, uno: string, varios: string) => `${n.toLocaleString("es-ES")} ${n === 1 ? uno : varios}`;

/**
 * Cifras de la cabecera: solo lo incluido en el plan Gratis (tipo, hitos,
 * noticias, datos documentados), sea cual sea el plan de quien la mira.
 */
function chipsGratis(info: ProyectoInfoExtra, b: FichaBloqueos): { key: string; label: string; value: string }[] {
  const visibles = info.datos.filter((dato) => dato.clave !== "nombre_publico");
  const hitos = visibles.filter((dato) => dato.bloque === "cronologia").length;
  const noticias = visibles.filter((dato) => dato.bloque === "prensa").length;
  const datos = visibles.length + b.cifras.length + b.actores.length + b.programa.length + (b.huecos ? 1 : 0);
  const out: { key: string; label: string; value: string }[] = [];
  const tipo = info.tipoEntrada ? TIPO_LABEL[info.tipoEntrada] : null;
  if (tipo) out.push({ key: "tipo", label: "Tipo", value: tipo });
  if (hitos) out.push({ key: "hitos", label: "Cronología", value: plural(hitos, "hito", "hitos") });
  if (noticias) out.push({ key: "prensa", label: "Prensa", value: plural(noticias, "noticia", "noticias") });
  if (out.length < 3 && datos) out.push({ key: "datos", label: "Investigación", value: plural(datos, "dato", "datos") });
  return out.slice(0, 3);
}

export function ResearchProjectHero({ title, location, subtitle, info, map, actions, follow = null }: {
  title: string;
  location: string;
  subtitle?: string | null;
  info: ProyectoInfoExtra;
  map: ReactNode;
  actions?: ReactNode;
  follow?: ReactNode;
}) {
  // La cabecera enseña siempre datos del plan Gratis, para todos: las cifras de
  // pago (viviendas, superficie, promotor) solo aparecen en la sección de datos.
  const metrics = chipsGratis(info, useFichaBloqueos());
  const [displayTitle, designation] = title.split(/\s[—–]\s/);
  const date = info.investigadoAt ? new Date(info.investigadoAt) : null;
  const updated = date && !Number.isNaN(date.getTime())
    ? date.toLocaleDateString("es-ES", { day: "numeric", month: "long", year: "numeric", timeZone: "Europe/Madrid" })
    : null;
  return (
    <header className="research-hero">
      <div className="research-hero-heading">
        <div>
          <p className="research-eyebrow">Explorador territorial <span>/</span> {location}</p>
          <h1>{displayTitle}</h1>
          {designation || subtitle ? <p className="research-subtitle">{designation || subtitle}</p> : null}
          {follow ? <div className="research-follow">{follow}</div> : null}
        </div>
        <a className="research-outline-link" href="#investigacion">Explorar investigación <span aria-hidden="true">↓</span></a>
      </div>
      <div className="research-territory">
        <div className="research-map">
          {map}
          <div className="research-map-caption"><span className="research-map-key" aria-hidden="true" /> Ámbito del proyecto <span>Cartografía interactiva</span></div>
        </div>
        <aside className="research-overview" aria-label="Resumen del proyecto">
          <p className="research-eyebrow">El proyecto en un vistazo</p>
          <h2>Territorio y contexto</h2>
          {info.resumen.trim() ? <p className="research-summary">{info.resumen}</p> : <p className="research-summary">Consulta los datos documentados y las fuentes de este proyecto en las secciones siguientes.</p>}
          {info.resumen.trim() ? <a className="research-read-more" href="#seccion-relato">Leer resumen completo <span aria-hidden="true">↗</span></a> : null}
          {metrics.length ? <dl className="research-metrics">
            {metrics.map(metric => <div key={metric.key}><dt>{metric.label}</dt><dd>{metric.value}</dd></div>)}
          </dl> : null}
          {actions ? <div className="research-source-actions">{actions}</div> : null}
          {updated ? <p className="research-updated">Investigación actualizada el {updated}</p> : null}
        </aside>
      </div>
    </header>
  );
}
