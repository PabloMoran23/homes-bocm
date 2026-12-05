import type { ProyectoInfoDato, ProyectoInfoExtra } from "@/lib/proyecto-info-extra";
import type { SigmaExpedienteMetric } from "@/lib/sigma-metrics";

/**
 * Qué parte de la investigación de una ficha ve cada visitante.
 *
 * - publico: lo que indexa Google y ve cualquiera. Contesta «qué es esto».
 *   Incluye los hitos de la cronología (fecha y título).
 * - cuenta: cuenta gratuita. Añade el relato completo, el detalle de cada hito
 *   y el enlace a la fuente de cada dato.
 * - completa: planes de pago o ficha desbloqueada. Añade cifras, quién está
 *   detrás, qué falta por confirmar, el análisis y el texto de las noticias de
 *   prensa (sin ella solo se ve su titular, medio y fecha).
 *
 * El recorte se hace siempre en el servidor: lo que no corresponde al nivel no
 * viaja al navegador (ni en el HTML ni en los datos de la página).
 */
export type FichaNivel = "publico" | "cuenta" | "completa";

/** Fichas completas al mes con el plan Gratis. */
export const FICHA_DESBLOQUEOS_MES = 3;

/** Lo que el visitante no ve, para enseñar el hueco sin el dato. */
export type FichaBloqueos = {
  /** Etiquetas de cifras ocultas (viviendas, edificabilidad…). */
  cifras: string[];
  /** Etiquetas de «quién» ocultas (promotor, propietarios…). */
  actores: string[];
  /** Etiquetas de datos con número dentro de «qué se va a construir». */
  programa: string[];
  /** Hay un apartado de «qué falta por confirmar». */
  huecos: boolean;
  /** Notas de análisis ocultas. */
  analisis: number;
  /** Hitos de cronología de los que solo se ve la fecha y el título (sin cuenta). */
  cronologia: number;
  /** Noticias de prensa de las que solo se ve el titular, el medio y la fecha. */
  prensa: number;
  /** El relato sigue más allá de lo visible. */
  relato: boolean;
  /** Chips destacados de la cabecera que se ocultan. */
  chips: Array<"num_viviendas" | "sup_total_m2" | "promotor">;
};

export const SIN_BLOQUEOS: FichaBloqueos = {
  cifras: [], actores: [], programa: [], huecos: false, analisis: 0, cronologia: 0, prensa: 0, relato: false, chips: [],
};

export function hayBloqueos(b: FichaBloqueos | null | undefined): boolean {
  if (!b) return false;
  return b.cifras.length > 0 || b.actores.length > 0 || b.programa.length > 0 || b.huecos || b.analisis > 0
    || b.cronologia > 0 || b.prensa > 0 || b.relato || b.chips.length > 0;
}

/** Hay algo que solo da un plan de pago (no basta con la cuenta gratuita). */
export function hayBloqueosDePago(b: FichaBloqueos | null | undefined): boolean {
  if (!b) return false;
  return b.cifras.length > 0 || b.actores.length > 0 || b.programa.length > 0 || b.huecos || b.analisis > 0 || b.prensa > 0 || b.chips.length > 0;
}

/** Corte del relato público: el primer párrafo, sin pasar de ~500 caracteres. */
export function relatoIntro(resumen: string): { intro: string; resto: string } {
  const text = resumen.trim();
  if (text.length <= 600) return { intro: text, resto: "" };
  // Se corta en un párrafo o en una frase completa; solo si no hay ninguna
  // a mano, en una palabra y con «…», nunca a mitad de frase sin avisar.
  const paragraphEnd = text.indexOf("\n\n");
  if (paragraphEnd >= 120 && paragraphEnd <= 520) {
    return { intro: text.slice(0, paragraphEnd).trim(), resto: text.slice(paragraphEnd).trim() };
  }
  const head = text.slice(0, 521);
  let sentenceEnd = -1;
  for (const m of head.matchAll(/[.!?…»)](?=\s)/g)) if (m.index >= 60) sentenceEnd = m.index + 1;
  if (sentenceEnd > 0) return { intro: text.slice(0, sentenceEnd).trim(), resto: text.slice(sentenceEnd).trim() };
  const wordEnd = text.lastIndexOf(" ", 420);
  if (wordEnd <= 0) return { intro: text, resto: "" };
  return { intro: `${text.slice(0, wordEnd).trim().replace(/[,;:]$/, "")}…`, resto: text.slice(wordEnd).trim() };
}

const CHIP_CLAVES = ["num_viviendas", "sup_total_m2", "promotor"] as const;

/** Cantidades escritas: «120 viviendas», «8.000 m²», «12 plantas», «1,5 ha», «3 millones de euros»… */
const CANTIDAD = /\d[\d.,]*\s*(%|viviendas?|vpp?o?\b|m²|m2|metros|hect[aá]reas?|ha\b|plantas?|alturas?|aparcamientos?|plazas?|€|euros?|millones?|habitantes|locales|oficinas|dormitorios|unidades)/i;

/** Dato que solo ve un plan de pago. */
function esDePago(dato: ProyectoInfoDato): boolean {
  if (dato.clave === "nombre_publico") return false;
  if (dato.bloque === "cifras" || dato.bloque === "actores") return true;
  if (dato.clave && (CHIP_CLAVES as readonly string[]).includes(dato.clave)) return true;
  // En «qué se va a construir» se ve la descripción; las cantidades, no, tampoco
  // si vienen escritas en el texto («120 viviendas», «8.000 m²»).
  if (dato.bloque === "programa" && (dato.valorNumero != null || CANTIDAD.test(dato.valor))) return true;
  return false;
}

/** Noticia de prensa sin la ficha completa: titular, medio y fecha; ni texto ni enlace. */
function soloTitular(dato: ProyectoInfoDato): ProyectoInfoDato {
  return { ...dato, valor: "", valorNumero: null, extracto: null, fuenteUrl: null };
}

function sinFuente(dato: ProyectoInfoDato): ProyectoInfoDato {
  return { ...dato, fuenteUrl: null, extracto: null };
}

/**
 * Recorta la investigación al nivel del visitante y devuelve, aparte, qué se ha
 * quitado (solo etiquetas y recuentos, nunca valores).
 */
export function recortarInvestigacion(
  info: ProyectoInfoExtra,
  nivel: FichaNivel,
): { info: ProyectoInfoExtra; bloqueos: FichaBloqueos } {
  if (nivel === "completa") return { info, bloqueos: SIN_BLOQUEOS };

  const bloqueos: FichaBloqueos = { ...SIN_BLOQUEOS, cifras: [], actores: [], programa: [], chips: [] };
  const datos: ProyectoInfoDato[] = [];
  for (const dato of info.datos) {
    if (esDePago(dato)) {
      if (dato.bloque === "cifras") bloqueos.cifras.push(dato.etiqueta);
      else if (dato.bloque === "actores") bloqueos.actores.push(dato.etiqueta);
      else if (dato.bloque === "programa") bloqueos.programa.push(dato.etiqueta);
      const chip = CHIP_CLAVES.find((clave) => clave === dato.clave);
      if (chip && !bloqueos.chips.includes(chip)) bloqueos.chips.push(chip);
      continue;
    }
    if (dato.bloque === "prensa") {
      bloqueos.prensa += 1;
      datos.push(soloTitular(dato));
      continue;
    }
    // Cronología sin cuenta: se ve cada hito (fecha y título); el detalle y la fuente, con cuenta.
    if (nivel === "publico" && dato.bloque === "cronologia") {
      bloqueos.cronologia += 1;
      datos.push(soloTitular(dato));
      continue;
    }
    datos.push(nivel === "publico" ? sinFuente(dato) : dato);
  }
  bloqueos.chips.sort((a, b) => CHIP_CLAVES.indexOf(a) - CHIP_CLAVES.indexOf(b));
  bloqueos.huecos = Boolean(info.huecos?.trim());
  bloqueos.analisis = info.hallazgos.length;

  let resumen = info.resumen;
  if (nivel === "publico") {
    const { intro, resto } = relatoIntro(info.resumen);
    resumen = intro;
    bloqueos.relato = Boolean(resto);
  }

  return {
    info: { ...info, resumen, datos, hallazgos: [], huecos: null },
    bloqueos,
  };
}

/** Campos de pago de las fichas sin investigación (anuncios de boletín). */
export type FichaCamposPago = {
  promotor: string | null;
  numViviendas: number | null;
  supTotalM2: number | null;
};

export const CAMPOS_PAGO_VACIOS: FichaCamposPago = { promotor: null, numViviendas: null, supTotalM2: null };

export function camposPagoBloqueados(campos: FichaCamposPago): string[] {
  const out: string[] = [];
  if (campos.promotor) out.push("Promotor");
  if (campos.numViviendas != null) out.push("Viviendas");
  if (campos.supTotalM2 != null) out.push("Superficie total");
  return out;
}

/** Estado de los desbloqueos del mes de una cuenta gratuita. */
export type FichaDesbloqueos = {
  limite: number;
  usados: number;
  restantes: number;
};

/** Respuesta de /api/ficha/acceso. */
export type FichaAccesoRespuesta = {
  nivel: FichaNivel;
  /** Ficha desbloqueada este mes (cuenta gratuita). */
  desbloqueada: boolean;
  /** Plan de pago en vigor. */
  pago: boolean;
  info: ProyectoInfoExtra | null;
  bloqueos: FichaBloqueos;
  campos: FichaCamposPago | null;
  desbloqueos: FichaDesbloqueos | null;
  /** Métricas del ayuntamiento (fichas de Madrid): solo con la ficha completa. */
  metric?: SigmaExpedienteMetric | null;
  error?: string;
};
