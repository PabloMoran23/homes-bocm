/** Orden natural de la tramitación: del plan a la obra. */
export const PHASE_ORDER = ['En tramitación', 'Aprobado', 'Gestión', 'Urbanización', 'Edificación', 'Otros trámites'];
/** Etapas que forman el recorrido visible en cada tarjeta. */
export const PHASE_STEPS = PHASE_ORDER.slice(0, 5);

/** `ink` sobre papel; `glow` sobre fondo oscuro. */
const PHASES: Record<string, {ink: string; glow: string}> = {
  'En tramitación': {ink: '#9a6a1f', glow: '#f0b35c'},
  Aprobado: {ink: '#1f4f53', glow: '#7cc4bc'},
  'Gestión': {ink: '#445a78', glow: '#a9c1e1'},
  'Urbanización': {ink: '#594e72', glow: '#c2b4dc'},
  'Edificación': {ink: '#4f7339', glow: '#a9d17f'},
  'Otros trámites': {ink: '#7d746a', glow: '#c4bbae'},
};

export function phaseTone(phase: string) {
  return PHASES[phase] || PHASES['Otros trámites'];
}

/** Qué significa cada etapa para quien busca suelo u obra. */
export const PHASE_HINT: Record<string, string> = {
  'En tramitación': 'Plan en exposición o aprobado inicialmente: aún puede cambiar.',
  Aprobado: 'Ordenación aprobada: falta repartir el suelo y urbanizar.',
  'Gestión': 'Reparto del suelo entre propietarios: reparcelación o junta.',
  'Urbanización': 'Calles y servicios en proyecto u obra: suelo casi listo.',
  'Edificación': 'Licencias u obras de edificación.',
  'Otros trámites': 'Trámite sin etapa clara en las fuentes.',
};
