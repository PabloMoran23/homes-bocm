# Simancas — fuentes y cobertura

## Tablón municipal

- Fuente legal de anuncios: [Tablón de anuncios de la sede electrónica](https://simancas.sedelectronica.es/board/).
- La [página inicial oficial de la sede](https://simancas.sedelectronica.es/info.0) enlaza el tablón y muestra un resumen de sus anuncios recientes. El Ayuntamiento dirige a la sede desde su [web oficial](https://aytosimancas.es/).
- Plataforma Gestiona (`simancas.sedelectronica.es`); se usa el lector común `municipio.gestiona_board.read_board` sin filtros de categoría, texto ni fecha.
- No se encontró un archivo histórico separado del tablón en la sede o en la web municipal. El tablón consultado expone los anuncios actualmente publicados; el resultado completo de Gestiona indica que no hay páginas adicionales. No se incluyen como sustitutos feeds generales provinciales, BOCyL/BOE, BDNS o la plataforma independiente de contratación. La sede enlaza al [BOP de Valladolid](https://bop.sede.diputaciondevalladolid.es/) y la web municipal a la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/), útiles como fuentes externas pero fuera de este tablón municipal.

### Captura local

La captura de `municipio.anuncios_runner.update` se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` (07-12-2026 UTC). Se visitó una página del tablón; el lector informó `clicks: 0`, `complete: true`, `truncated: false` y encontró 6 avisos. La respuesta viva no ofreció control «Mostrar más» ni otra paginación.

Todos los registros incluyen URL oficial de vista previa, título, expediente, procedimiento, categoría, descripción y fecha de publicación documentada. Cada fecha se normalizó a ISO:

| Fecha de publicación | Categoría | Procedimiento | Expediente |
| --- | --- | --- | --- |
| 2026-11-27 | Anuncios | Actividades o Cursos | 1830/2026 |
| 2026-11-25 | Anuncios | Actividades o Cursos | 1682/2026 |
| 2026-05-11 | Ordenanzas y reglamentos | Modificaciones de las Condiciones de Trabajo | 568/2026 |
| 2026-02-18 | Empleo Público | Subvenciones Solicitadas a Otra Administración | 1258/2025 |
| 2024-07-30 | Anuncios | Calidad Ambiental | 756/2024 |
| 2023-10-19 | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 979/2023 |

Los seis registros quedan como `pendiente` para clasificación posterior. La captura contiene avisos de actividad municipal, normativa, empleo y medio ambiente y no limita los temas capturados.

## Planeamiento urbanístico (salida normal de proyectos)

- Feed oficial: [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León (PLAU), Simancas](https://servicios.jcyl.es/PlanPublica/lplanes.plau?municipio=47161).
- La página municipal de [Normativa urbanística](https://aytosimancas.es/normativa-urbanistica/) identifica como vigente el PGOU de Simancas aprobado en 2006 y enlaza al archivo de la Junta. PLAU confirma el INE 47161, presenta documentos municipales por páginas y ofrece enlaces oficiales de boletín o índice de documentos.
- El adaptador consulta «Todos los documentos» y activa además «Mostrar históricos», que el archivo ofrece públicamente. La lectura verificada visitó 7 páginas (la inicial y seis resultados AJAX con offsets 15, 30, 45, 60, 75 y 90) y recogió 103 registros únicos, incluidos los históricos. PLAU documentó fecha de publicación en 98 y fecha de acuerdo en 102; 58 filas ofrecieron enlace a archivos. Las fechas vacías se dejan vacías. Los IDs se basan en el identificador de documento PLAU. No se inventan geometrías y estos resultados mantienen `publication_ready: false`.
- PLAU es un archivo oficial de planeamiento; no se mezcla con la captura general de anuncios. El feed no sustituye al tablón municipal.

## Fuentes y límites

No se verificó un registro público de licencias concedidas; por eso `licencias.enabled` es `false`. La fuente de planeamiento sí es verificable, por eso `proyectos.enabled` permanece `true`. `schedule.enabled` y `geocode.jitter_missing` se mantienen desactivados.
