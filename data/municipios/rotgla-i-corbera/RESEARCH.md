# Rotglà i Corberà: fuentes oficiales

## Tablón municipal

- Sede electrónica oficial (Diputació de València / Sedipualb@): https://rotglaicorbera.sede.dival.es/
- Listado vigente: https://rotglaicorbera.sede.dival.es/tablondeanuncios/
- Archivo público y selectores de año/página: https://rotglaicorbera.sede.dival.es/tablondeanuncios/default.aspx?pub=false
- RSS municipal: https://rotglaicorbera.sede.dival.es/tablondeanuncios/tablon_rss.aspx
- Cada fila enlaza al detalle en `.../tablondeanuncios/anuncio.aspx?id=...`; el detalle ofrece adjuntos descargables bajo `.../documento.aspx?id=...&modo=guardar`.

La portada enlaza expresamente «Ver todos los anuncios» al tablón propio del ayuntamiento. Aunque el dominio está alojado por la Diputació, es un tablón municipal dedicado. La sede también enlaza la plataforma de contratación, pero es un servicio independiente y no se incluye en esta captura. No se encontró una gaceta municipal separada. El BOP de Valencia es una publicación provincial general, por lo que queda fuera de este alcance.

## Captura y cobertura

Captura de lectura pública ejecutada mediante `municipio.anuncios_runner.update` el 2026-12-06, con `manifest._output_dir` apuntando a `evidence/`. Resultado: 31 filas deduplicadas, `truncated=false`; el lector visitó el tablón vigente y recorrió los selectores públicos de años y páginas del archivo (16 años disponibles, páginas anunciadas por cada selección). El HTTP respondió correctamente, sin autenticación. La página vigente mostró el edicto publicado el 2026-11-17.

La lista expone título y período de exposición. En esta lectura las fechas de inicio abarcan de 2024-12-05 a 2026-11-17; las fechas de fin llegan a 2027-01-30. Se conserva `fecha_publicacion` como el inicio del período expuesto y `fecha_fin` como el fin mostrado en la fuente; no se infieren fechas ausentes. Se leyeron los 31 detalles individuales, que aportan sus sellos de fecha y 77 vínculos a adjuntos en total. Los campos de expediente, categoría y procedimiento no aparecen en las filas/detalles consultados; no se inventan. El RSS verificado es un espejo de anuncios recientes y no ofrece cobertura de archivo equivalente, por lo que el listado archivado es la fuente de captura.

La sede ofrece anuncios publicados y un selector de archivo por año/página. La captura incluye los registros que devuelven esas páginas públicas y mantiene el estado completo según la paginación reportada por la sede. No incluye anuncios retirados que el propio archivo no exponga ni feeds provinciales generales.

## Planeamiento y otros datos

No se verificó un feed oficial municipal de expedientes/proyectos urbanísticos; por ello `proyectos.enabled=false`. La sede y el tablón publican avisos urbanísticos junto con el resto de las materias, y esos avisos sí se capturan sin filtros. La existencia de documentos de planeamiento en publicaciones oficiales no constituye por sí misma un feed fiable de proyectos vigentes. No se encontró un registro público de licencias concedidas (`licencias.enabled=false`). Horarios desactivados y sin jitter de geocodificación.

## Evidencia local

`evidence/anuncios.jsonl` y `evidence/anuncios_state.json` son la salida del lector live. `municipal-home.html`, `notice-board.html`, `archive-page.html` y `notice-board.rss` conservan las respuestas públicas consultadas durante la verificación.
