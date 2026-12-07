# Pozohondo: fuentes y cobertura

## Tablón municipal

- Fuente principal oficial: [Tablón de anuncios de la sede electrónica](https://pozohondo.sedipualba.es/tablondeanuncios/default.aspx), alojado en Sedipualba para el Ayuntamiento de Pozohondo.
- Archivo público expuesto por la propia sede: [anuncios con `pub=false`](https://pozohondo.sedipualba.es/tablondeanuncios/default.aspx?pub=false). La página muestra anuncios retirados/expirados y no presenta controles de página adicionales.
- Espejo RSS del mismo tablón: [suscripción RSS](https://pozohondo.sedipualba.es/tablondeanuncios/tablon_rss.aspx).
- La web municipal [Pozohondo.es](https://pozohondo.es/) enlaza la sede como tablón municipal. El [BOP de Albacete](https://www.dipualba.es/bop/) es un boletín provincial general y no se captura como un feed municipal aparte; se conservan los avisos municipales que el ayuntamiento publica en su tablón, incluidos los que mencionan el BOP.

El adaptador consulta el listado vigente, el listado público `pub=false` y el RSS; deduplica por el identificador de anuncio Sedipualba. Luego abre cada ficha para recoger el título, fechas y documentos adjuntos. El listado de archivo expuso 30 filas, el vigente 12 y el RSS 12 (superpuestos); la unión produjo 42 anuncios con 42 identificadores estables distintos. Para la captura del 2026-12-06 se visitaron ambas listas, el RSS y las 42 fichas, sin errores ni páginas de continuación expuestas. `anuncios_state.json` informa `complete: true`, 42 filas y `truncated: false`.

Fechas de publicación explícitas disponibles: 2023-07-14 a 2026-12-02 (42/42). Fechas finales de exposición: 42/42. Fichas con adjuntos: 42/42. Las páginas no proporcionan campos separados de expediente, categoría, procedimiento o descripción; esos campos se dejan vacíos. Los documentos adjuntos y sus títulos se preservan como enlaces oficiales. No se restringe la captura por tema: incluye avisos laborales, bandos, contratación, hacienda, urbanismo y cualquier otro asunto publicado.

La captura local de verificación está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` (generada con `municipio.anuncios_runner.update` usando `_output_dir=evidence/`). La lista de archivo devuelve los 30 registros que la sede expone actualmente; no se encontró un indicador de que existan páginas adicionales ni un catálogo histórico mayor. Esta cobertura describe lo públicamente expuesto en la fecha de captura.

## Planeamiento y proyectos

Se revisó la web [oficial municipal](https://pozohondo.es/) y su sección [Normativa Municipal](https://pozohondo.es/normativa-municipal/). No se identificó un inventario municipal vigente, mantenido y consultable de instrumentos de planeamiento o proyectos con un feed fiable. La ficha de anuncio sobre información pública urbanística que aparezca en el tablón se captura como anuncio, pero no constituye por sí misma un feed de planeamiento. Por ello `proyectos.enabled: false`; no se generan proyectos a partir de anuncios ni se infieren fechas o geometrías.

`licencias.enabled: false` y `schedule.enabled: false`; no se verificó un registro público fiable de licencias ni una fuente municipal fiable de ejecución programada. `geocode.jitter_missing: false`.
