# Benasque: avisos, planeamiento y cobertura

Captura pública y de solo lectura realizada el **2026-12-06**. Las páginas HTML y respuestas consultadas se conservaron en `evidence/pages/`; el resultado del lector quedó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Tablón municipal

Fuente principal: [Tablón electrónico del Ayuntamiento de Benasque](https://benasque.sedipualba.es/tablondeanuncios/default.aspx), alojado en la sede oficial Sedipualba. El ayuntamiento también enlaza el tablón desde su [portal web](https://www.benasque.es/tabl%C3%B3n-de-anuncios), pero esa página no presenta registros de avisos; se consultó y conservó como evidencia.

Fuentes que devuelve el adaptador como unión deduplicada:

- [Avisos vigentes](https://benasque.sedipualba.es/tablondeanuncios/default.aspx): 9 registros en la página consultada.
- [Archivo público de avisos](https://benasque.sedipualba.es/tablondeanuncios/default.aspx?pub=false): 197 registros en 7 páginas; se visitaron las siete páginas mediante el selector de página del formulario (6 transiciones). Los avisos visibles cubren fechas de publicación desde `2025-03-20` hasta `2026-11-27`.
- [RSS oficial del tablón](https://benasque.sedipualba.es/tablondeanuncios/tablon_rss.aspx): 9 items; coinciden con la vista vigente y se conservan como fuente además de la página HTML.
- Se abrieron las 206 páginas oficiales de detalle. La unión produjo **206 avisos únicos**, con `complete: true` y `truncated: false` en `evidence/anuncios_state.json`.

Cada registro conserva un ID estable basado en el identificador de anuncio Sedipualba, URL de detalle, título, URL de listado de procedencia, fechas de publicación y fin cuando se muestran, fecha de sello y enlaces a los documentos adjuntos. La captura incluye avisos de empleo, sesiones y actas, ayudas, ordenanzas, padrones y demás materias; no se aplican filtros por tema. Se encontraron 294 enlaces de adjuntos en total. Las páginas no exponen campos de categoría original, procedimiento, expediente ni descripción estructurada, por lo que esos valores quedan vacíos. Los 206 avisos están marcados `clase: pendiente` por el pipeline.

## Planeamiento

El [apartado de Urbanismo municipal](https://www.benasque.es/urbanismo) deriva a su [portal de transparencia sobre planeamiento](https://benasque.cumpletransparencia.es/Ordenacion/planes-de-ordenacion-urbana-y-publicacion-del-plan-general-d), que dirige al [Archivo de Planeamiento de IDEAragón](https://idearagon.aragon.es/SIUa/archivo) para consultar el planeamiento general y de desarrollo por municipio. Esta fuente es un archivo documental consultable, no un feed fiable de publicaciones o expedientes municipales con fechas para captura normalizada. Por ello `proyectos.enabled: false`; la cobertura automática de proyectos de planeamiento queda desactivada hasta disponer de una fuente de publicaciones estructurada.

El [Perfil del Contratante](https://contrataciondelestado.es/wps/portal/plataforma) es un servicio de contratación separado y no se captura como tablón municipal. El [Boletín Oficial de Aragón](https://www.boa.aragon.es/) y el boletín provincial general tampoco se incorporan como feeds generales; no se encontró un espejo o archivo de ediciones dedicado exclusivamente a Benasque.

## Configuración y límites

- `codigo_ine`: `22054`; provincia: Huesca; comunidad autónoma: Aragón.
- `anuncios.enabled: true`, lector adaptador y tablón oficial de Sedipualba configurado en el manifest.
- `proyectos.enabled: false` por la falta de un feed fiable de publicaciones de planeamiento.
- `licencias.enabled: false`: no se verificó un registro público y fiable de licencias concedidas.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.
- El lector recorrió todas las páginas ofrecidas por la vista pública consultada. No se detectaron fallos, páginas repetidas ni límites durante esta captura.
