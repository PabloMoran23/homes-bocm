/** Enlace al radar en modo «por dirección» (lo que hay cerca de un punto). */
export function radarDireccionHref(params: { q?: string | null; lat?: number | string | null; lng?: number | string | null; radio?: number | string | null } = {}) {
  const query = new URLSearchParams({ modo: "direccion" });
  if (params.q) query.set("q", String(params.q));
  if (params.lat != null && params.lng != null && params.lat !== "" && params.lng !== "") {
    query.set("lat", String(params.lat));
    query.set("lng", String(params.lng));
  }
  if (params.radio) query.set("radio", String(params.radio));
  return `/radar?${query}`;
}

/** Lee los parámetros de las antiguas URL de «Tu zona» (/boletin, /radar/zona). */
export function radarDireccionDesde(params: Record<string, string | string[] | undefined>) {
  const one = (key: string) => (typeof params[key] === "string" ? (params[key] as string) : null);
  const radius = Number(one("radiusM"));
  const radio = [300, 500, 1000, 2000].includes(radius) ? radius : radius > 1500 ? 2000 : radius > 650 ? 1000 : radius > 0 && radius < 400 ? 300 : null;
  return radarDireccionHref({ q: one("q"), lat: one("lat"), lng: one("lng"), radio });
}
