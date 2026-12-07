# El Gastor: fuentes de anuncios y planeamiento

Consulta y captura realizadas el 2026-12-06. Las páginas HTML y los JSONL de la captura se conservan en `evidence/`.

## Anuncios municipales

- Fuente oficial: [tablón de anuncios de la sede electrónica de El Gastor](https://elgastor.sedelectronica.es/board/), servido por Gestiona. El manifest fija `anuncios.enabled: true` y esa URL; el lector compartido `municipio.gestiona_board` recorre el tablón sin filtrar por categoría.
- Páginas: una respuesta HTML, cinco filas, cero clics de paginación. La página no presentó control «Mostrar más», enlace a archivo histórico ni otros listados. El lector devolvió `truncated: false`; la captura está completa respecto del listado expuesto en esa lectura.
- Captura: cinco avisos, todos `clase: pendiente`, con ID Gestiona estable, URL de vista previa, título, fecha de publicación, expediente, procedimiento y categoría cuando aparecen. La página no dio fecha fin como campo de tablón ni enlaces de adjuntos separados.

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría |
| --- | --- | --- | --- | --- |
| 2026-12-02 | DECRETO 2026-0615 [Resolución PR/2026/267 - Actuación genérica sin propuesta] | 1021/2026 | Contrataciones | Anuncios |
| 2026-12-01 | PCAP (PLIEGO DE CLAUSULAS ADMINISTRATIVAS PARTICULARES) | 1021/2026 | Contrataciones | Anuncios |
| 2026-11-09 | DECRETO 2026-0576 [DECRETO APROBACION PUNTUACION DEFINITIVA DE BAREMACIÓN, CONCURSO-OPOSICIÓN Y CONSTITUCION DE BOLSA, ESTABILIZACIÓN DE PUESTO TCO-A. DE CULURA] | 713/2024 | Procedimiento Genérico | Anuncios |
| 2025-01-24 | LISTA DEFINITIVA CANDIDATOS A JURADO HASTA 31/12/2026 | 609/2024 | Procedimiento Genérico | Anuncios |
| 2016-11-08 | Publicacion Ordenanza en BOP | 163/2016 | ORD- Fiscal Prestacion Compensatoria No urbanizable | Ordenanzas y reglamentos |

Las fechas de fin no constan en la tabla. El texto «HASTA 31/12/2026» del título se conserva literalmente. La vista previa se enlaza en cada registro; por ejemplo, [PCAP](https://elgastor.sedelectronica.es/preview-document/f1f3bb9d-887b-4ddc-a4ae-733f346bab58) y [anuncio de ordenanza](https://elgastor.sedelectronica.es/preview-document/28d27068-4410-4c28-9a65-6fde7401b310).

La sede provincial dispone de un [tablón general de edictos](https://sede.dipucadiz.es/edictos/) y de documentos que indican exposición paralela en tablones municipales y provincial. La consulta comprobada no reveló un tablón, una lista ni un archivo de edictos dedicado a El Gastor; por ello no se añade como espejo municipal ni se declara incompleto el tablón de El Gastor por no reproducir publicaciones provinciales generales. El [BOP de Cádiz](https://www.bopcadiz.es/) es el boletín provincial general y queda fuera de esta captura.

## Planeamiento y proyectos

- Fuente municipal dedicada: [portal del PBOM de El Gastor en Diputación de Cádiz](https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/el-gastor/pbom/), enlazado desde la [página municipal de planeamiento](https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/el-gastor/index.html) y anunciado por el [Ayuntamiento](https://www.elgastor.es/noticias/342-el-ayuntamiento-habilita-el-portal-web-sobre-el-planeamiento-urbanistico-municipal.html).
- Captura del inventario: una página del PBOM, ocho PDF oficiales enlazados. El adaptador conserva los títulos de enlace, las URL absolutas, el inventario de origen e IDs deterministas. Los documentos se capturan como inventario de proyecto; no se atribuyen fechas, aprobación, vigencia ni geometrías que la lista no muestra. `publication_ready` queda en `false` y `geometry_status` en `unavailable`.
- Documentos encontrados: hojas 1036-24-35 y 1036-25-36; documento de avance EGpbom; cartografía de información y de ordenación del avance; documento de información ambiental (DIE); memoria de valoración de impacto subsanada; y panel.
- La fuente acredita que se trata de la elaboración del PBOM y presenta documentos del avance. Se mantiene `proyectos.enabled: true` para conservar estos documentos en la salida normal de proyectos. No se halló un feed geográfico o coordenadas fiables.

## Evidencia y validación

- `evidence/elgastor-gestiona-board-2026-12-06.html`: respuesta del tablón leída por la captura.
- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: cinco filas, estado `complete: true`, cero clics.
- `evidence/dipucadiz-el-gastor-planning-index-2026-12-06.html` y `evidence/dipucadiz-el-gastor-pbom-2026-12-06.html`: páginas oficiales revisadas.
- `evidence/proyectos.jsonl`: ocho documentos del PBOM recuperados por el adaptador.
- `python -m unittest municipio.test_el_gastor`: tres pruebas pasan, incluida una captura de empleo (no urbanismo) y paginación sintética con dos páginas a través del lector compartido.
