import { PHASE_HINT, PHASE_STEPS, phaseTone } from "@/components/radar/radarTheme";
import type { FichaEtapa } from "@/lib/load-ficha-etapa";

export function formatFechaHito(value: string | null | undefined): string | null {
  if (!value) return null;
  const date = new Date(value.length === 10 ? `${value}T12:00:00` : value);
  if (Number.isNaN(date.getTime())) return null;
  return date.toLocaleDateString("es-ES", { day: "numeric", month: "long", year: "numeric", timeZone: "Europe/Madrid" });
}

/** Recorrido «del plan a la obra» con la etapa actual del proyecto marcada. */
export function FichaEtapas({ etapa }: { etapa: FichaEtapa | null }) {
  if (!etapa) return null;
  const actual = PHASE_STEPS.indexOf(etapa.fase);
  if (actual < 0) return null;
  const tono = phaseTone(etapa.fase).ink;
  const fecha = formatFechaHito(etapa.ultimoHito);
  return (
    <section className="ficha-etapas" aria-label="Etapa del proyecto" style={{ "--fase": tono } as React.CSSProperties}>
      <div className="ficha-etapas-cabecera">
        <p className="ficha-etapas-kicker">Del plan a la obra</p>
        <p className="ficha-etapas-actual"><strong>{etapa.fase}</strong> · {PHASE_HINT[etapa.fase]}</p>
        {fecha ? <p className="ficha-etapas-fecha">Último hito documentado: {fecha}</p> : null}
      </div>
      <ol className="ficha-etapas-pasos">
        {PHASE_STEPS.map((paso, index) => (
          <li key={paso} data-estado={index < actual ? "hecho" : index === actual ? "actual" : "pendiente"} aria-current={index === actual ? "step" : undefined}>
            <span className="ficha-etapas-barra" aria-hidden="true" />
            <span className="ficha-etapas-nombre">{paso}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
