/** Vista Avisos del radar (la abre el contador de la cabecera). */
export const RADAR_ALERTS_HREF = '/radar?vista=avisos';

/**
 * Ya en /radar no hace falta navegar: la cabecera pide la vista con este evento
 * (una navegación de Next a `?vista=…` no remonta el radar ni lanza popstate).
 */
export const OPEN_VIEW_EVENT = 'homes:radar-vista';

export function openRadarView(view: string) {
  window.dispatchEvent(new CustomEvent(OPEN_VIEW_EVENT, {detail: view}));
}
