# Pedralba — fuentes municipales

## Tablón oficial de anuncios

- Fuente capturada: [Tablón de anuncios de la Sede Electrónica de Pedralba](https://pedralba.sedelectronica.es/board/).
- Plataforma: Gestiona. Se usa `municipio.gestiona_board.read_board` con `anuncios.enabled: true`; no hay lector municipal ni filtro por categoría, asunto o fecha.
- Páginas visitadas en la captura local: 1 (página inicial); 0 clics de paginación. La página anunció 7 filas y el lector devolvió 7 registros, `truncated: false`, `complete: true`.
- La sede también enlaza el tablón desde su [página de inicio](https://pedralba.sedelectronica.es/info.0). La consulta web automatizada recibió una redirección repetitiva de `info.0`, pero la URL directa `/board/` respondió públicamente y fue la fuente usada.
- No se encontró un enlace público a archivo histórico ni páginas adicionales en el tablón; la tabla muestra las exposiciones disponibles, incluida alguna publicación antigua, pero no acredita un archivo exhaustivo de anuncios ya retirados. La cobertura se limita por ello a todos los registros expuestos por el tablón durante cada captura. No se informa como omisión la falta de un BOP provincial general ni de un servicio de contratación separado.
- Sitio municipal enlazado desde directorios institucionales: `https://www.pedralba.es/`; en la comprobación en vivo respondió HTTP 500. No se halló en él una réplica oficial legible del tablón. No se encontró otra réplica dedicada alojada por la Diputación.

### Registros de la captura viva

La captura se ejecutó el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. El estado y las siete filas están preservados en `evidence/anuncios_state.json` y `evidence/anuncios.jsonl`.

Todos los registros tienen ID Gestiona derivado del host y UUID de documento, URL de previsualización, título, expediente, procedimiento, categoría y descripción. La tabla no expuso fecha de fin. Fechas de publicación expresas: 2026-12-04 (2), 2026-12-01 (1), 2025-01-21 (1), 2024-10-10 (1) y 2010-09-06 (2).

| Fecha de publicación | Título publicado | Expediente | Procedimiento | Categoría |
| --- | --- | --- | --- | --- |
| 2026-12-04 | Anexo I convocatoria para la concesión de ayudas | 1939/2026 | Concesión de Subvenciones | Ayudas y Subvenciones |
| 2026-12-04 | Modelo de solicitud | 1939/2026 | Concesión de Subvenciones | Ayudas y Subvenciones |
| 2026-12-01 | Anuncio de la convocatoria | PLN/2026/7 | Convocatoria de El Pleno | Anuncios |
| 2025-01-21 | Listado definitivo candidatos-as a jurado bienio 2025-2026 | 1798/2024 | Acceso a la Información Pública | Anuncios |
| 2024-10-10 | Anuncio listado provisional de candidatos a jurado bienio 2025-2026 | 1798/2024 | Acceso a la Información Pública | Anuncios |
| 2010-09-06 | ACUERDO DEL PLENO DE CREACION DE PERFIL DE CONTRATANTE | Mis Documentos | Otros | Ordenanzas y reglamentos |
| 2010-09-06 | ORDENANZA REGULADORA DE CREACION Y FUNCIONAMIENTO DEL REGISTRO ELECTRÓNICO MUNICIPAL | Mis Documentos | Otros | Ordenanzas y reglamentos |

La categoría «Anuncios», aunque genérica, se conserva tal como la publica la sede. Las nuevas capturas quedan pendientes de clasificación por la canalización compartida.

## Planeamiento y proyectos

- Se revisó la lista [LOTUP de la Generalitat](https://prevencionincendiosgva.es/Planificacion/LOTUPList), cuya fila de Pedralba enlaza el archivo [LOTUP461918.zip](https://prevencionincendiosgva.es/Documents/planes_LOTUP/46/LOTUP461918.zip) y un documento de acuerdo.
- Se descargó el ZIP público para comprobar su contenido: contiene capas GIS como `areas_susceptibles_actuacion_PIF` e `instalaciones_riesgo_IF`, es decir, información de prevención de incendios forestales. Aunque la tabla usa el rótulo “LOTUP”, no es un inventario de actuaciones o expedientes de planeamiento urbanístico municipal. No se ingiere como proyecto ni se derivan coordenadas.
- La Generalitat describe el trámite [REPLA, inscripción en el Registro Autonómico de Instrumentos de Planeamiento Urbanístico](https://sede.gva.es/es/detall-tramit?id_proc=20054), pero en esta revisión no se localizó un inventario público consultable de Pedralba que permita verificar y recorrer registros y documentos como feed. El [informe ministerial de planeamiento de la Comunitat Valenciana](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf) sirve de contexto estático, no de feed municipal actualizado.
- Por falta de una fuente de captura fiable, `proyectos.enabled: false`. Esto deja fuera la ficha histórica del planeamiento y modificaciones hasta que pueda verificarse una fuente pública oficial navegable.

## Otras fuentes oficiales relacionadas

- [Boletín Oficial de la Provincia de Valencia — Diputación de Valencia](https://bop.dival.es/): boletín provincial general, fuera del alcance del tablón municipal. Ejemplo indexado de un anuncio de Pedralba: [BOP 2025/09644](https://bop.dival.es/bop/downloads?anuncioNumReg=2025%2F09644&lang=es).
- El catálogo de trámites y los servicios electrónicos de la sede, incluida contratación, son enlaces de interés, pero no se incorporan como fuentes de anuncios salvo que sean un tablón municipal dedicado.

## Validación

- `python -m unittest municipio.test_pedralba`: 2 pruebas correctas con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.
- La prueba de captura sintética recorre dos páginas mediante la paginación Wicket del lector compartido y conserva un aviso no urbanístico; también valida la preservación de categoría, procedimiento y fecha del parser.
- Captura viva con `municipio.anuncios_runner.update`: `status=ok`, 7 filas, 0 clics, `truncated=false`.
