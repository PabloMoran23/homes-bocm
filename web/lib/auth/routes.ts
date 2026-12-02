/**
 * Rutas de la plataforma que exigen sesión. Las fichas, proyectos y portada
 * siguen abiertas para que se indexen; el valor de uso (mapa, zona y radar)
 * queda tras el login.
 */
export const PROTECTED_PREFIXES = ['/explore', '/boletin', '/radar', '/cuenta'] as const;

/** Excepciones dentro de rutas protegidas (enlaces de correo que deben abrir sin sesión). */
const PUBLIC_EXCEPTIONS = ['/radar/baja', '/radar/acceso', '/radar/dev'] as const;

const matches = (pathname: string, prefix: string) => pathname === prefix || pathname.startsWith(`${prefix}/`);

export function isProtectedPath(pathname: string) {
  if (PUBLIC_EXCEPTIONS.some(prefix => matches(pathname, prefix))) return false;
  return PROTECTED_PREFIXES.some(prefix => matches(pathname, prefix));
}

/** Páginas de autenticación (si ya hay sesión, no tiene sentido mostrarlas). */
export const AUTH_PAGES = ['/entrar', '/registro'] as const;

/** Solo rutas internas: evita redirecciones abiertas a otros dominios. */
export function safeNext(value: string | null | undefined, fallback = '/radar') {
  if (!value || !value.startsWith('/') || value.startsWith('//') || value.startsWith('/\\')) return fallback;
  // El navegador ignora tabuladores y saltos de línea al leer una URL: «/\t/otro.com» acabaría en otro dominio.
  if (/[\u0000-\u001F\u007F\s\\]/.test(value)) return fallback;
  try {
    if (new URL(value, 'https://homes.local').origin !== 'https://homes.local') return fallback;
  } catch {
    return fallback;
  }
  if (AUTH_PAGES.some(page => matches(value.split('?')[0], page))) return fallback;
  return value.slice(0, 500);
}

export function loginUrl(next: string) {
  return `/entrar?next=${encodeURIComponent(next)}`;
}

/** Activado por defecto; `NEXT_PUBLIC_AUTH_GOOGLE=0` lo oculta. */
export const GOOGLE_ENABLED = process.env.NEXT_PUBLIC_AUTH_GOOGLE !== '0';

/** Parámetro con el que una ficha vuelve del acceso para terminar de seguir el proyecto. */
export const SEGUIR_PARAM = 'seguir';

const REASONS: Record<string, string> = {
  '/explore': 'Entra para usar el mapa de urbanismo.',
  '/boletin': 'Entra para seguir lo que se mueve en tu zona.',
  '/radar': 'Entra para usar el radar de oportunidades.',
  '/cuenta': 'Entra para ver tu cuenta.',
};

/** Texto del modal según la sección a la que se quería entrar. */
export function reasonFor(target: string) {
  const [path, query = ''] = target.split('?');
  if (new URLSearchParams(query).has(SEGUIR_PARAM)) return 'Crea tu cuenta gratuita para seguir este proyecto. Te avisaremos por correo de sus cambios.';
  return Object.entries(REASONS).find(([prefix]) => matches(path, prefix))?.[1];
}
