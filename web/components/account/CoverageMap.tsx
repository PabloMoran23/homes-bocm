import {CANARIAS_BOX, COVERAGE_VIEWBOX, PROVINCE_SHAPES} from '@/lib/radar-coverage-shapes';

/** Nivel de cobertura por provincia (clave de PROVINCE_SHAPES). Solo el nivel: nunca cifras ni fuentes. */
export type CoverageLevels = Record<string, 0 | 1 | 2 | 3>;

const LEVELS = [
  {label: 'Próximamente', fill: '#ece6da'},
  {label: 'Primeros datos', fill: '#c9dcd4'},
  {label: 'En crecimiento', fill: '#7fa89c'},
  {label: 'Cobertura amplia', fill: '#1f4f53'},
] as const;

/**
 * Mapa de cobertura del radar: qué zonas están más trabajadas, sin revelar
 * volúmenes ni de dónde salen los datos. Componente de servidor (SVG estático).
 */
export function CoverageMap({levels}: {levels: CoverageLevels}) {
  const [x1, y1, x2, y2] = CANARIAS_BOX;
  return (
    <section aria-labelledby="coverage-title" className="mx-auto mb-12 max-w-5xl px-4 sm:px-6">
      <div className="grid items-center gap-8 rounded-3xl border border-[#e6dfd2] bg-[#fffdf8] p-6 sm:p-8 md:grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)]">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--portal-accent)]">Cobertura</p>
          <h2 id="coverage-title" className="mt-2 text-2xl font-semibold leading-tight text-slate-900">Un radar que crece cada día</h2>
          <p className="mt-3 text-[15px] leading-relaxed text-slate-600">
            Así está hoy. En algunas zonas ya vemos casi todo lo que se mueve; en otras estamos empezando.
            Trabajamos a diario para sumar información en toda España.
          </p>
          <p className="mt-3 text-[15px] leading-relaxed text-slate-600">
            Antes de suscribirte, mira cómo está tu zona. Si echas en falta la tuya,{' '}
            <a href="mailto:info@homes-urbanismo.es?subject=Mi%20zona%20en%20el%20radar" className="font-medium text-[var(--portal-accent)] underline underline-offset-2">
              escríbenos</a>: tenemos en cuenta las zonas que nos pedís.
          </p>
          <ul className="mt-5 grid grid-cols-2 gap-x-4 gap-y-2 text-sm text-slate-700">
            {[...LEVELS].reverse().map(level => (
              <li key={level.label} className="flex items-center gap-2">
                <span aria-hidden className="h-3 w-3 shrink-0 rounded-[4px] border border-black/5" style={{background: level.fill}} />
                {level.label}
              </li>
            ))}
          </ul>
        </div>
        <svg viewBox={COVERAGE_VIEWBOX} role="img" aria-label="Mapa de España con el nivel de cobertura del radar por provincia" className="h-auto w-full">
          <rect x={x1} y={y1} width={x2 - x1} height={y2 - y1} rx="14" fill="none" stroke="#e6dfd2" strokeWidth="1.5" />
          {Object.entries(PROVINCE_SHAPES).map(([key, shape]) => {
            const level = LEVELS[levels[key] ?? 0];
            return (
              <path key={key} d={shape.d} fill={level.fill} stroke="#fffdf8" strokeWidth="1.2" strokeLinejoin="round">
                <title>{`${shape.name}: ${level.label.toLowerCase()}`}</title>
              </path>
            );
          })}
        </svg>
      </div>
    </section>
  );
}
