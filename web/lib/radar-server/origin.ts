import 'server-only';

import {networkInterfaces} from 'node:os';

/** IP de este equipo en la red local (wifi/ethernet), sin interfaces de Docker. */
function lanAddress() {
  for (const [name, list] of Object.entries(networkInterfaces())) {
    if (/^(docker|br-|veth|virbr|lo)/.test(name)) continue;
    const ipv4 = list?.find(item => item.family === 'IPv4' && !item.internal);
    if (ipv4) return ipv4.address;
  }
  return null;
}

/**
 * Origen público para enlaces de correo y de Stripe. RADAR_APP_URL manda; si
 * no está, se usa el origen de la petición solo si es local o del dominio.
 */
export function appOrigin(request: Request) {
  const configured = process.env.RADAR_APP_URL;
  if (configured) return configured.replace(/\/$/, '');
  const origin = new URL(request.url).origin;
  const host = new URL(origin).hostname;
  if (host === 'localhost' || host === '127.0.0.1' || host === 'homes-urbanismo.es' || host.endsWith('.homes-urbanismo.es')) return origin;
  return 'https://homes-urbanismo.es';
}

/**
 * Origen para los enlaces de los correos de acceso. En desarrollo usa la IP
 * local en vez de localhost, para que el enlace abra también desde el móvil
 * (misma red). La sesión queda en ese origen.
 */
export function mailOrigin(request: Request) {
  const origin = appOrigin(request);
  const url = new URL(origin);
  if ((url.hostname === 'localhost' || url.hostname === '127.0.0.1') && process.env.NODE_ENV !== 'production') {
    const lan = lanAddress();
    if (lan) url.hostname = lan;
  }
  return url.origin;
}
