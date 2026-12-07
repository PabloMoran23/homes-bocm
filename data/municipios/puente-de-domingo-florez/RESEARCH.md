# Puente de Domingo Flórez: fuentes oficiales

## Tablón municipal

- Fuente principal: [Tablón de anuncios de la sede electrónica](https://puentededomingoflorez.sedelectronica.es/board/), plataforma Gestiona. Se lee con `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y esa URL oficial.
- La portada de la sede ([inicio](https://puentededomingoflorez.sedelectronica.es/)) también enlaza el tablón. La web municipal ([Ayuntamiento](https://www.puentededomingoflorez.com/)) enlaza a la misma sede y tiene una página de noticias, pero no se identificó allí otro tablón o boletín de publicaciones oficiales.
- Se siguió el enlace «Archivo» mostrado por la sede: lleva a `/dossier.1`, catálogo de trámites con la solicitud «Consulta de Fondos del Archivo», no a un archivo histórico del tablón. No se encontró un archivo público adicional de anuncios. El enlace «Urbanismo y Vivienda» lleva a `/dossier.2`, catálogo de trámites urbanísticos, no a una lista de publicaciones de planeamiento.
- Capture local solicitada, ejecutada el 2026-12-06 con `municipio.anuncios_runner.update` y `manifest._output_dir` establecido en `evidence/`: estado `ok`, 7 avisos, 0 clics de paginación, `truncated: false`, `complete: true`. Se visitó la portada `/board/`; no apareció control «Mostrar más» en esta lectura. El JSONL y el estado de captura se conservaron en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- El tablón publica el título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista del documento. Los siete registros conservaron el procedimiento y categoría originales; no se informó fecha de fin en las filas. El enlace oficial por aviso apunta a `preview-document/<UUID>`.

| Fecha de publicación | Título | Categoría | Procedimiento | Expediente |
| --- | --- | --- | --- | --- |
| 2026-11-19 | Anexos Ayudas Natalidad | Ayudas y Subvenciones | Concesión de Subvenciones | 553/2026 |
| 2026-11-16 | Convocatoria de Ayudas al fomento de la Natalidad en el Municipio de Puente de Domingo Flórez año 2026 (Bop de León 217 de fecha 16 de Noviembre 2026) | Ayudas y Subvenciones | Concesión de Subvenciones | 553/2026 |
| 2026-11-11 | 122-PUENTE DE DOMINGO FLÓREZ.pdf Numero Censo electores nacionales residentes a 01 de Octubre de 2026 | Anuncios | Padrón Municipal de Habitantes | 48/2026 |
| 2026-10-27 | Anuncio apertura nuevo período de información pública Ordenanza Reguladora del cementerio municipal | Ordenanzas y reglamentos | Aprobación o Modificación de Ordenanza Fiscal Reguladora | 157/2026 |
| 2026-10-27 | Anuncio nuevo período exposición pública aprobación inicial de la derogación parcial de la Ordenanza Fiscal de la Tasa por ocupación de subsuelo, suelo y vuelo de la vía pública | Ordenanzas y reglamentos | Aprobación o Modificación de Ordenanza Fiscal Reguladora | 198/2026 |
| 2026-08-10 | Anuncio Bop de León, nº 05 de Agosto 2027, Aprobación Festivos Locales 2027 | Anuncios | Fiestas | 217/2026 |
| 2025-02-07 | Lista Definitiva de Candidatos a Jurado (vigencia hasta el 31 de diciembre de 2026) | Anuncios | Certificados o Informes | 365/2024 |

La portada oficial anuncia siete registros en una sola página en la captura realizada. No se aplicaron filtros por tema, categoría ni fecha. El Boletín Oficial de la Provincia de León publica también anuncios municipales, pero es un boletín provincial general y queda fuera de esta captura municipal; la sede incluye un enlace a la Plataforma de Contratación del Sector Público, servicio independiente que tampoco se incorpora como tablón municipal.

## Planeamiento y proyectos

No se localizó un feed o archivo fiable de publicaciones de planeamiento en las páginas municipales comprobadas. La sección «Urbanismo y Vivienda» de Gestiona es un catálogo de trámites (solicitudes de licencia, planeamiento y otros procedimientos), no un inventario de documentos o expedientes publicados. Por ello `proyectos.enabled` queda en `false`; no se infiere un feed a partir del catálogo. `licencias.enabled` y `schedule.enabled` también quedan en `false`.

## Validación

- `python -m unittest municipio.test_puente_de_domingo_florez`: 2 pruebas, correctas. Incluye un aviso no urbanístico con categoría/procedimiento originales y una lectura simulada de dos páginas.
- Captura en vivo: 7 anuncios; sin error ni páginas parciales detectadas.
