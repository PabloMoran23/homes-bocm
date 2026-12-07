# Cañada (Alicante)

## Fuentes de anuncios

- Tablón oficial municipal Gestiona: <https://canyada.sedelectronica.es/board/>. El sitio municipal lo enlaza como «Tablón de anuncios» y el Portal de Transparencia, en «Información general» y «Documentos expuestos a información pública», remite al mismo tablón. El lector compartido Gestiona devuelve todos los anuncios que aparecen en la lista, sin filtros. En la captura del 2026-12-06 devolvió 5 avisos, 0 clics de paginación, `truncated=false`.
- Enlaces institucionales: <https://www.canyada.es/el-ayuntamiento/> y <https://transparencia.canyada.es/informacion-general/>.
- La página «Documentos expuestos a información pública» describe esos expedientes, pero su enlace conduce al tablón; no expone una lista o archivo adicional independiente: <https://transparencia.canyada.es/informacion-de-relevancia-juridica/documentos-expuestos-a-informacion-publica/>.
- Probé `/board/archive/` y devuelve 404. La URL del tablón con `?archive=true` responde con la misma lista vigente; no se encontró un archivo público específico de anuncios en la sede o en el portal de transparencia. El tablón responde sin denegación.
- No se añade el BOP de Alicante ni la contratación provincial como fuentes: son feeds generales independientes, no un espejo dedicado del tablón municipal.

## Captura observada

La captura en vivo mediante `municipio.anuncios_runner.update` escribió `anuncios.jsonl` y `anuncios_state.json` en `evidence/`. Visitó una página (la lista del tablón), obtuvo 5 avisos y fue completa (`clicks=0`, `truncated=false`). Las fechas publicadas disponibles son 2026-11-17 (1), 2026-11-27 (2), 2026-11-30 (1) y 2026-12-04 (1). Las categorías originales fueron «Anuncios» (3), «Ayudas y Subvenciones» (1) y «Urbanismo» (1). El lector conservó títulos, expedientes, procedimientos, categorías, descripciones, IDs Gestiona y URLs oficiales de vista previa expuestos por la sede. La captura incluye anuncios no urbanísticos, como una subvención y el anuncio del II Plan de Igualdad. La sede no expuso fechas de fin ni adjuntos directos en las filas del tablón.

## Planeamiento y otros datos

La web municipal enlaza a su página de urbanismo y medio ambiente: <https://transparencia.canyada.es/informacion-de-relevancia-juridica/urbanismo-y-medio-ambiente/>. Esta explica que el repositorio de instrumentos de planeamiento es el Registro Autonómico de Instrumentos de Planeamiento Urbanístico de la Generalitat Valenciana: <https://mediambient.gva.es/es/web/urbanismo/registro-autonomico-de-instrumentos-de-planeamiento-urbanistico>. La página municipal no incluye un índice municipal de expedientes, actuaciones o feed de proyectos; por eso `proyectos.enabled=false`. La página sí ofrece planes de prevención y actuación ambiental, pero no constituyen un feed de proyectos urbanísticos.

`licencias.enabled=false`: no se verificó un registro público y fiable de licencias. `schedule.enabled=false` y `geocode.jitter_missing=false` según el alcance de esta integración.
