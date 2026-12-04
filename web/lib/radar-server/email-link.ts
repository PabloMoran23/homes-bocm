import 'server-only';

import {createHmac, timingSafeEqual} from 'node:crypto';

/**
 * Firma de los enlaces de los correos de avisos: un token por aviso, que solo
 * sirve para anotar el clic de ese aviso (no el token de baja de la cuenta,
 * que daría de baja los avisos si se filtrara).
 */
function secret() {
  return process.env.RADAR_LINK_SECRET || process.env.CRON_SECRET || '';
}

export function signAviso(aviso: number): string | null {
  const key = secret();
  if (!key || !Number.isSafeInteger(aviso) || aviso <= 0) return null;
  return createHmac('sha256', key).update(`aviso-clic:${aviso}`).digest('base64url').slice(0, 22);
}

export function verifyAviso(aviso: number, token: string): boolean {
  const expected = signAviso(aviso);
  if (!expected || typeof token !== 'string' || !/^[A-Za-z0-9_-]{22}$/.test(token)) return false;
  return timingSafeEqual(Buffer.from(token), Buffer.from(expected));
}
