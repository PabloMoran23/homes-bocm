# Coslada — investigación portal ayuntamiento

## Resumen

| Campo | Valor |
|-------|-------|
| Slug | `coslada` |
| Web oficial | https://coslada.es |
| Sede electrónica | https://sede.ayto-coslada.es |
| CMS | WordPress (Yoast SEO, Zn framework) + subsite `/politica-territorial/` |
| BOCM en pipeline | 24 entradas |

## URLs base y páginas semilla

| Recurso | URL |
|---------|-----|
| Portal principal | https://coslada.es |
| Política territorial / urbanismo | https://coslada.es/politica-territorial/urbanismo/ |
| Planeamiento (PERI, estudios detalle, reparcelación) | https://coslada.es/politica-territorial/urbanismo/planes-y-proyectos/planeaminentos/ |
| Estudios de detalle | https://coslada.es/politica-territorial/urbanismo/planes-y-proyectos/estudios-detalle/ |
| Proyectos de urbanización | https://coslada.es/politica-territorial/urbanismo/planes-y-proyectos/urbanizacion/ |
| PGOU y modificaciones | https://coslada.es/politica-territorial/urbanismo/pgou/ |
| Convenios urbanísticos | https://coslada.es/politica-territorial/urbanismo/convenios-urbanisticos/ |
| Trámites obra (informativo) | https://coslada.es/politica-territorial/urbanismo/impresos-administrativos/tramites-obra/ |
| Trámites actividad | https://coslada.es/politica-territorial/urbanismo/impresos-administrativos/tramites-actividad/ |
| Transparencia urbanismo | https://coslada.es/transparencia/urbanismo-y-obras-publicas/ |
| Sede / registro | https://sede.ayto-coslada.es |

**Nota entorno agente:** `cosladapre.toools.es` ya no resuelve. `coslada.es` publica un certificado Sectigo cuyo servidor no envía el intermedio (AIA `SectigoPublicServerAuthenticationCAOVR36`); el adapter completa esa cadena con el PEM de `municipio/gis/` y mantiene la raíz del sistema. `planes-planeamiento/` y `planes-pgou/` responden 404; el inventario vigente está en `planeaminentos/` (slug del ayuntamiento), `estudios-detalle/`, `urbanizacion/` y `pgou/`.

## Cómo se listan expedientes / proyectos

- **Formato:** HTML WordPress con rejillas `document-icon-row` / `document-icon` (plugin gestor documental).
- Cada fila agrupa PDFs de un mismo expediente (ficha, certificados, BOCM, tablón).
- Títulos en `<span class="title">` junto a miniatura; enlaces directos a `/wp-content/uploads/sites/6/.../*.pdf`.
- **PGOU:** listado plano de memorias, planos, certificados y estudios ambientales por modificación (Barrio del Jarama, etc.).
- **Convenios:** PDFs de aprobación inicial/definitiva y convenio firmado (Avda. España 20, Garaeta, Américas 8, …).
- No hay API JSON ni Drupal views; scrape determinista por HTML + regex.

## Cómo se publican licencias

- **Sede electrónica** (`sede.ayto-coslada.es`): trámites de licencia de obra mayor/menor, actividad, DR — **sin tablón público accesible** en el entorno de scraping.
- **Web informativa:** páginas de trámites en impresos administrativos (obra, actividad, vía pública) con formularios PDF descargables.
- **No** hay dataset abierto de concesiones ni listado tipo STA/Getafe.
- Estrategia adapter: páginas informativas de trámites (patrón Pozuelo) + `min_rows: 0` en validación de licencias.

## Geometría / visor

- **geometry_status:** `unavailable`
- **Fuentes revisadas:**
  - Enlace desde urbanismo a visor regional **SITCM** (Comunidad de Madrid): https://idem.madrid.org/cartografia/sitcm/html/visor.htm — mapa PGOU regional, sin query por código de expediente municipal ni WFS por proyecto.
  - PDFs de planeamiento (planos, fichas) sin GeoJSON embebido ni servicio ArcGIS municipal detectado.
  - Sede y tablón no accesibles para comprobar visor embebido.
- **Estrategia:** no implementar `_fetch_geometry`; el orquestador usará centroide municipio + jitter.
- **Limitaciones:** solo documentación PDF; visor regional no enlazable a expediente.

## Limitaciones

- Sin listado público de licencias concedidas.
- Sin geometría por expediente.
- Paginación en blog urbanismo (noticias de obras) — excluido del adapter (no son expedientes).
- El servidor TLS de `coslada.es` omite el intermedio Sectigo; sin ese PEM la verificación falla y el adapter devolvía cero filas.

## Adapter implementado

- `municipio/adapters/coslada.py` — `CosladaAyuntamientoAdapter`
- Fuentes: rejillas PDF planeamiento + PGOU + convenios; licencias informativas.
