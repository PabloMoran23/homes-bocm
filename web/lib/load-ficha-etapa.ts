import { cache } from "react";
import { radarRecords } from "@/lib/radar-live";

/** Etapa del proyecto en el recorrido «del plan a la obra» y fecha de su último hito. */
export type FichaEtapa = { fase: string; ultimoHito: string | null };

/**
 * Etapa que el radar ya calcula para cada proyecto. Es información gratuita
 * (la ve cualquiera en las tarjetas del radar). Si falla, la ficha se pinta sin barra.
 */
export const loadFichaEtapa = cache(async function loadFichaEtapa(radarId: string | null | undefined): Promise<FichaEtapa | null> {
  if (!radarId) return null;
  try {
    const [card] = await radarRecords([radarId]);
    if (!card?.phase) return null;
    return { fase: card.phase, ultimoHito: card.lastEvent || null };
  } catch (error) {
    console.warn("[ficha] etapa no disponible:", error instanceof Error ? error.message : error);
    return null;
  }
});
