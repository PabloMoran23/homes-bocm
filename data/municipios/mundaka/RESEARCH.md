# Mundaka: fuentes y captura

## Fuentes examinadas

- Sitio municipal: https://www.mundaka.eus/es-ES/Paginas/default.aspx
- Índice público de sitemaps: https://www.mundaka.eus/sitemap.xml
- Sitemaps incluyen artículos publicados bajo `https://www.mundaka.eus/es-ES/Noticias/Paginas/` y archivo histórico municipal. El adaptador recorre el sitemap index completo y cada página de Noticias indicada, sin filtro temático ni de fecha. La sección Noticias contiene avisos y convocatorias, pero no es un tablón oficial de edictos dedicado.
- Guía de sede electrónica oficial: https://www.mundaka.eus/es-ES/Tramites
- Boletín Oficial de Bizkaia, buscador y archivo general: https://www.bizkaia.eus/es/boletin-oficial-de-bizkaia. Es el boletín provincial general, no un espejo municipal dedicado, por lo que queda fuera de esta captura. Publica acuerdos de Mundaka (incluido planeamiento), pero no se identificó un archivo por municipio dedicado.

La portada es Microsoft SharePoint y expone listas REST públicas de navegación y páginas. El sitemap es una fuente indexada verificable y permite el archivo paginado a través de sitemaps enlazados. Las rutas probadas `/es-ES/SedeElectronica/Paginas/TablonAnuncios.aspx`, `/es-ES/Tramites/Paginas/TablonAnuncios.aspx`, `/es-ES/Ayuntamiento/Paginas/TablonAnuncios.aspx`, `/es-ES/Paginas/Tablon.aspx`, `/es-ES/Anuncios/Paginas/Default.aspx` y `/eu-ES/Orriak/Iragarki-taula.aspx` devolvieron HTTP 404 el 2026-12-06. No se halló un tablón dedicado ni una sede electrónica alternativa verificable. Por ello, el archivo de Noticias es una cobertura oficial útil pero parcial y no se presenta como el tablón completo.

## Captura en vivo

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir=Path("evidence")`.

- Índice raíz y un sitemap hijo visitados (2 documentos sitemap; `clicks: 2` en el resultado del runner).
- 7 páginas de Noticias visitadas; 7 filas únicas en `evidence/anuncios.jsonl`; estado `status: ok`, `complete: true` para los sitemaps enumerados. El sitemap agrupa publicaciones recientes y no muestra un archivo histórico exhaustivo.
- Fechas explícitas documentadas en las URL: 2026-09-30, 2026-10-01, 2026-10-06, 2026-10-28, 2026-11-02, 2026-11-10 y 2026-11-13. Títulos y texto descriptivo disponibles en todas; cuatro registros enlazan un adjunto municipal. No se hallaron campos publicados de expediente, categoría o procedimiento.
- Incluye aviso de horario del polideportivo, convocatorias culturales y órdenes del día de plenos; no se filtró por materia.
- Limitación: captura completa de las páginas Noticias referenciadas por el sitemap, pero no se ha verificado que Noticias sea el tablón oficial de edictos ni que agote sus publicaciones. El municipio queda bloqueado para declarar cobertura íntegra de anuncios hasta verificar un tablón o espejo oficial dedicado. Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Cobertura de planificación

No se verificó un feed fiable de expedientes de planeamiento municipal, así que `proyectos.enabled=false`. Los anuncios de planeamiento del BOB son publicaciones legales puntuales, no un registro de proyectos. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.
