# Càlig: fuentes municipales

## Anuncios oficiales

- Tablón electrónico oficial Gestiona: <https://calig.sedelectronica.es/board/>.
- La sede enlaza al tablón desde su menú «Tablón de anuncios». El listado público contiene Documento, Expediente, Procedimiento, Categoría, Descripción y Fecha de Publicación. Los documentos se enlazan mediante páginas oficiales `preview-document`.
- Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`: 1 página leída, 0 pulsaciones de «Más resultados», 3 anuncios, `truncated=false`/`complete=true`. El listado no presentó control de paginación en esta lectura.
- Metadatos de publicación observados:

  | Título | Categoría | Procedimiento | Expediente | Fecha de publicación |
  | --- | --- | --- | --- | --- |
  | Anuncio de la convocatoria | Órganos de gobierno | Convocatoria de La Junta de Gobierno Local | JGL/2026/24 | 2026-11-26 |
  | 034-CÀLIG | Anuncios | Procedimiento Genérico | 167/2026 | 2026-11-25 |
  | jurado | Anuncios | Juzgado de Paz | 1330/2026 | 2026-11-20 |

- Se conserva la respuesta pública del tablón en `evidence/calig-board-page-001.html`; la captura procesada está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- No se encontró un archivo histórico de anuncios separado ni una réplica municipal específica en la Diputación. La página actual se presenta como el tablón vigente. La sede enlaza al BOP de Castellón, DOGV y BOE, pero son boletines generales y no se incorporan como fuentes municipales completas. El perfil del contratante apunta a `https://contrataciondelestado.es`, un servicio independiente fuera del alcance del tablón.
- La sede también ofrece <https://calig.sedelectronica.es/transparency>, con categorías como normativa, ayudas, contratación y urbanismo. Es el portal de transparencia institucional, no un listado de avisos del tablón ni un archivo de publicaciones; se conserva como enlace útil, sin mezclar documentos de transparencia con anuncios.

No se observaron errores ni páginas fallidas en el listado vigente. La captura representa el contenido actualmente publicado en el tablón; no afirma recuperar avisos retirados que no estén expuestos en un archivo público.

## Planeamiento, licencias y otros feeds

- La web municipal es <https://www.calig.es/>. Se revisó la navegación pública y no se identificó un inventario o feed municipal consultable de expedientes de planeamiento. La referencia institucional al PGOU no ofrece desde la navegación revisada una relación de expedientes/proyectos capturable. Por ello `proyectos.enabled` permanece en `false`; los anuncios de planeamiento que aparezcan en el tablón entran en la captura general de anuncios.
- El visor cartográfico y los conjuntos de datos de planeamiento de la Generalitat son fuentes de cartografía/clasificación regional, no una lista municipal fiable de proyectos o de su estado de tramitación: <https://visor.gva.es/visor/> y <https://dadesobertes.gva.es/es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-clasificacion-urbanistica>.
- No se verificó un registro público fiable de licencias concedidas; `licencias.enabled` es `false`. No se verificó una fuente de ejecución programada; `schedule.enabled` es `false`. No se derivan coordenadas.

## Validación

- `python -m unittest municipio.test_calig`: 3 pruebas aprobadas. Incluye una publicación de empleo (no urbanismo) y una respuesta simulada de dos páginas para comprobar que la unión de páginas funciona. La captura real tuvo una sola página.
- El estado de la captura real está en `evidence/anuncios_state.json`; los 3 registros conservan categoría, procedimiento, expediente, descripción, enlace y fecha ISO cuando fue publicada.
