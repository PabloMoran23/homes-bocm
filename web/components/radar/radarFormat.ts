import type {RadarOpportunity} from '@/lib/radar';

const integer = new Intl.NumberFormat('es-ES', {maximumFractionDigits: 0, useGrouping: 'always'});

export function formatNumber(value: number) {
  return integer.format(value);
}

/**
 * Recuentos del catálogo en aproximado («40+», «600+», «6k+»): orientan sin
 * revelar el tamaño exacto de la base. Por debajo de 10, la cifra exacta.
 */
export function approxCount(value: number) {
  if (!Number.isFinite(value) || value < 10) return formatNumber(Math.max(0, Math.floor(value || 0)));
  if (value < 1000) {
    const step = value < 100 ? 10 : 100;
    return `${Math.floor(value / step) * step}+`;
  }
  // Con todas sus cifras («36.400+»): se lee como lo que es, mucha información.
  return `${formatNumber(Math.floor(value / 100) * 100)}+`;
}

/** Superficies grandes en hectáreas, el resto en m². */
/** «sin novedades», «1 novedad», «600+ novedades». */
export function novedadesLabel(value: number) {
  if (value <= 0) return 'sin novedades';
  return `${approxCount(value)} ${value === 1 ? 'novedad' : 'novedades'}`;
}

const sinTildes = (text: string) => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();

/**
 * Provincias que se pueden elegir: con algo dentro y sin las que son en
 * realidad un municipio pegado a su provincia («Vícar-Almería»).
 */
export function provinciasElegibles<T extends {name: string; total: number}>(provinces: T[], selected = ''): T[] {
  const nombres = new Set(provinces.map(p => sinTildes(p.name)));
  return provinces.filter(p => {
    if (p.name === selected) return true;
    if (p.total <= 0) return false;
    const partes = p.name.split('-');
    return !(partes.length > 1 && nombres.has(sinTildes(partes[partes.length - 1])));
  });
}

/** Municipios que se pueden elegir: con algo dentro (los vacíos suelen ser duplicados con otro nombre). */
export function municipiosElegibles<T extends {slug: string; total: number}>(towns: T[], selected = ''): T[] {
  return towns.filter(m => m.total > 0 || m.slug === selected);
}

export function formatArea(m2: number) {
  return m2 >= 100_000 ? `${new Intl.NumberFormat('es-ES', {maximumFractionDigits: 1}).format(m2 / 10_000)} ha` : `${integer.format(m2)} m²`;
}

/** «hace 3 semanas» a partir de una fecha ISO. */
export function relativeDate(iso: string | null | undefined, today = new Date()) {
  if (!iso) return null;
  const days = Math.floor((today.getTime() - new Date(`${iso}T00:00:00Z`).getTime()) / 86_400_000);
  if (days < 0) return null;
  if (days === 0) return 'hoy';
  if (days === 1) return 'ayer';
  if (days < 14) return `hace ${days} días`;
  if (days < 60) return `hace ${Math.round(days / 7)} semanas`;
  if (days < 730) return `hace ${Math.round(days / 30.4)} meses`;
  return `hace ${Math.floor(days / 365)} años`;
}

/** Viviendas protegidas citadas en el texto de la cifra, si las hay. */
export function protectedHomes(text: string | null | undefined) {
  if (!text) return null;
  const match = text.match(/(\d{1,3}(?:\.\d{3})*|\d+)\s*(?:viviendas\s+)?(?:de\s+)?(?:protecci[oó]n|protegid|VPP|VPO|VPPB|VPPL|habitatges? protegits?|habitatge protegit)/i);
  return match ? Number(match[1].replace(/\./g, '')) : null;
}

/** Las cifras que un usuario mira primero, solo las que existen. */
export function headlineFacts(o: RadarOpportunity) {
  const facts: {value: string; label: string; title?: string}[] = [];
  if (o.homes.value !== null) {
    const protectedCount = protectedHomes(o.homesText);
    facts.push({
      value: formatNumber(o.homes.value),
      label: protectedCount && protectedCount < o.homes.value ? `viviendas · ${formatNumber(protectedCount)} protegidas` : 'viviendas',
      title: o.homesText || undefined,
    });
  }
  if (o.buildable.value !== null) facts.push({value: formatArea(o.buildable.value), label: 'edificables'});
  if (o.surface) facts.push({value: formatArea(o.surface), label: 'de ámbito'});
  return facts;
}

/** Texto corto del último cambio detectado, para la tarjeta. */
export function changeLabel(change: RadarOpportunity['change']) {
  if (!change) return null;
  const detail = change.detail as {despues?: string; campo?: string};
  const text = change.type === 'nueva_operacion' ? 'Nueva en el radar'
    : change.type === 'nuevo_hito' ? 'Nuevo hito'
    : change.type === 'avance_etapa' ? `Avanza a ${detail.despues || 'otra etapa'}`
    : detail.campo === 'viviendas' ? 'Viviendas cuantificadas'
    : detail.campo === 'superficie' ? 'Superficie documentada'
    : detail.campo === 'promotor' ? 'Promotor identificado' : 'Dato nuevo';
  return {text, when: relativeDate(change.detectedAt.slice(0, 10))};
}

export function completenessLabel(score: number | undefined) {
  if (score === undefined) return null;
  if (score >= 5) return {label: 'Ficha completa', level: 3};
  if (score >= 3) return {label: 'Buena información', level: 2};
  if (score >= 1) return {label: 'Información parcial', level: 1};
  return {label: 'Solo registro', level: 0};
}
