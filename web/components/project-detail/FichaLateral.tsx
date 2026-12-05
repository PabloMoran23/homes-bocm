"use client";

import { FichaResumenAcceso, useFichaAcceso } from "@/components/ficha-acceso/FichaAcceso";
import { SeguirProyectoLateral } from "@/components/seguir-proyecto/SeguirProyecto";
import { PHASE_HINT, phaseTone } from "@/components/radar/radarTheme";
import { formatFechaHito } from "./FichaEtapas";
import { RadarPromo } from "./RadarPromo";
import type { FichaEtapa } from "@/lib/load-ficha-etapa";

/**
 * Columna que acompaña la lectura de la ficha: dónde está el proyecto,
 * seguirlo y la ficha completa. Sustituye a las cajas que había bajo la cabecera.
 */
export function FichaLateral({ etapa, municipio }: { etapa: FichaEtapa | null; municipio?: string | null }) {
  const acceso = useFichaAcceso();
  const fecha = formatFechaHito(etapa?.ultimoHito);
  const mostrarAcceso = Boolean(acceso && (acceso.nivel !== "completa" || acceso.desbloqueada));
  return (
    <aside className="ficha-lateral" aria-label="Seguimiento y acceso a la ficha">
      <div className="ficha-lateral-tarjeta">
        {etapa ? (
          <div className="ficha-lateral-estado" style={{ "--fase": phaseTone(etapa.fase).ink } as React.CSSProperties}>
            <p className="ficha-lateral-kicker">Estado del proyecto</p>
            <p className="ficha-lateral-fase"><span aria-hidden="true" />{etapa.fase}</p>
            {PHASE_HINT[etapa.fase] ? <p className="ficha-lateral-texto">{PHASE_HINT[etapa.fase]}</p> : null}
            {fecha ? <p className="ficha-lateral-fecha">Último hito: {fecha}</p> : null}
          </div>
        ) : null}
        <SeguirProyectoLateral />
        {mostrarAcceso ? <div className="ficha-lateral-acceso"><FichaResumenAcceso lateral /></div> : null}
        <RadarPromo variante="lateral" municipio={municipio} />
      </div>
    </aside>
  );
}
