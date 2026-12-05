import type {Metadata} from 'next';
import Link from 'next/link';
import {PlansPage} from '@/components/account/AccountPages';
import {CoverageMap, type CoverageLevels} from '@/components/account/CoverageMap';
import {radarOptions} from '@/lib/radar-live';
import {PROVINCE_SHAPES} from '@/lib/radar-coverage-shapes';
import {PlanComparativa} from '@/components/account/PlanComparativa';

// El mapa de cobertura cambia despacio: se recalcula cada hora.
export const revalidate = 3600;

const plain = (text: string) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().trim();
/** Nombre de provincia del radar → clave del mapa (los nombres oficiales pueden ser dobles: «Alacant/Alicante»). */
const SHAPE_BY_NAME = new Map(Object.entries(PROVINCE_SHAPES).flatMap(([key, shape]) => shape.name.split('/').map(name => [plain(name), key] as const)));

/** Nivel por provincia según el movimiento del último año. Solo sale el nivel, nunca las cifras. */
async function coverageLevels(): Promise<CoverageLevels | null> {
  try {
    const info = await radarOptions();
    const levels: CoverageLevels = {};
    for (const province of info.provinces) {
      const key = SHAPE_BY_NAME.get(plain(province.name));
      if (!key) continue;
      const level = province.recent >= 150 ? 3 : province.recent >= 40 ? 2 : province.total > 0 ? 1 : 0;
      levels[key] = Math.max(levels[key] ?? 0, level) as CoverageLevels[string];
    }
    return levels;
  } catch (error) {
    console.error('[planes] cobertura', error);
    return null;
  }
}

export const metadata: Metadata = {
  title: 'Planes',
  description: 'Entérate el primero de los proyectos de tu zona o de toda España: fichas completas con cifras, promotor, documentos y análisis, avisos diarios, filtros y exportación.',
  alternates: {canonical: '/planes'},
};

export default async function Planes() {
  const levels = await coverageLevels();
  return (
    <>
      <PlansPage />
      <PlanComparativa />
      {levels && <CoverageMap levels={levels} />}
      <p className="mx-auto mb-10 max-w-5xl px-4 text-center text-xs leading-relaxed text-slate-500 sm:px-6">
        Precios sin IVA; se añade el 21 % en la factura. El pago anual equivale a diez meses. La primera suscripción incluye 14 días de prueba y
        puedes cancelar cuando quieras desde tu cuenta. Al suscribirte aceptas los{' '}
        <Link href="/legal/terminos" className="underline hover:text-slate-700">Términos de suscripción</Link> y la{' '}
        <Link href="/legal/privacidad" className="underline hover:text-slate-700">Política de privacidad</Link>.
      </p>
    </>
  );
}
