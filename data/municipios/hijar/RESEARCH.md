# Híjar — fuentes y captura municipal

## Fuentes oficiales consultadas

- Tablón vigente: <https://hijar.sedipualba.es/tablondeanuncios/default.aspx>
- Archivo «Anuncios publicados», con filtro «Todos los años» y paginador: <https://hijar.sedipualba.es/tablondeanuncios/default.aspx?pub=false>
- Detalle público de cada anuncio: `https://hijar.sedipualba.es/tablondeanuncios/anuncio.aspx?id={codigo}`. El detalle enlaza los documentos oficiales en `documento.aspx`.
- RSS oficial del tablón: <https://hijar.sedipualba.es/tablondeanuncios/tablon_rss.aspx>. Es un acceso complementario de actualidad; el listado paginado y sus detalles son la fuente de captura completa.
- La sede municipal enlaza el tablón desde su [página de inicio](https://hijar.sedipualba.es/default.aspx). El aviso legal identifica esta sede como titularidad del Ayuntamiento de Híjar.

La captura consulta el listado vigente y el archivo de publicaciones de todos los años. La lista vigente aporta 7 registros; el archivo aporta 214 registros en sus 8 páginas. Se deduplican por el código numérico oficial del anuncio y se guardan 221 avisos distintos. Se visitaron las dos listas, las páginas 1–8 del archivo (7 POST de paginación) y los 221 detalles: 230 páginas HTML en total. El adaptador no usa filtros temáticos ni omite categorías.

## Captura verificada

Ejecución del 2026-12-06 mediante `municipio.anuncios_runner.update`, con `_output_dir` en `evidence/`:

- Resultado: `status=ok`, 221 avisos, 7 pasos de paginación, `truncated=false`, estado completo.
- Identificadores estables: `sedipualba-hijar-{codigo_anuncio}`.
- En los 221 registros la lista y el detalle documentan fecha de inicio/publicación, fecha de fin, sello temporal y código de anuncio. El intervalo de fechas de publicación encontrado es 2022-05-31 a 2026-11-30.
- Los 221 detalles contienen enlaces a documentos; se extrajeron 330 enlaces de adjuntos en total. El detalle no presenta un campo de expediente distinto del código de anuncio, ni una categoría/área o procedimiento individual, ni una descripción textual adicional. Esos datos quedan ausentes cuando la fuente no los ofrece; no se infieren del título.
- Las páginas de origen HTML quedaron preservadas en `evidence/hijar/` (dos listados, ocho páginas de archivo y 221 detalles). La captura JSONL y el estado están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- El test local `python -m unittest municipio.test_hijar` pasa e incluye un anuncio de empleo (no urbanismo) y paginación de varias páginas.

## Alcance y límites

Se verificó un tablón municipal y su archivo histórico oficial; ambos responden públicamente. No se encontró un espejo oficial municipal separado ni un inventario municipal independiente de planeamiento que permita alimentar proyectos con registros verificables. Por eso `proyectos.enabled=false`; las publicaciones urbanísticas que aparecen en el tablón sí se capturan como anuncios. `licencias.enabled=false` y `schedule.enabled=false`. El BOP de Teruel es una publicación provincial general, no un archivo dedicado exclusivamente a Híjar, y queda fuera de esta captura. La Plataforma de Contratación del Sector Público figura como trámite independiente, no como tablón municipal, y también queda fuera.
