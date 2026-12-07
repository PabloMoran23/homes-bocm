# Serradilla: fuentes y captura

Revisión de fuentes y captura pública de solo lectura: **2026-12-06**.

## Tablones y archivos oficiales

1. [Tablón electrónico de la sede de Serradilla](https://serradilla.sedelectronica.es/board/) es el tablón vigente de esPublico Gestiona. Se utiliza `municipio.gestiona_board.read_board`; la paginación «Mostrar más» se completó sin errores.
2. [Tablón de anuncios del sitio municipal](https://www.serradilla.es/tablon-de-anuncios/) es una segunda fuente oficial. Expone un buscador público por fechas y páginas de detalle; las entradas son avisos municipales, en su mayoría reproducciones de documentos del BOP de Cáceres. Se recorrió el intervalo completo consultable (1900–2026-12-06), dividiendo automáticamente cualquier consulta que alcanzara el límite de 100 resultados. Se recuperaron los detalles y enlaces de documentos de cada entrada.

La captura de `municipio.anuncios_runner.update` escribió [anuncios.jsonl](../../../evidence/anuncios.jsonl) y [anuncios_state.json](../../../evidence/anuncios_state.json), con `_output_dir` apuntando a `evidence/`.

| Fuente | Páginas consultadas | Avisos únicos | Fechas de publicación | Metadatos de origen |
| --- | ---: | ---: | --- | --- |
| Sede Gestiona | 2 (página inicial y 1 respuesta AJAX) | 25 | 2012-03-26 a 2026-12-03 | 25/25 con fecha, categoría y procedimiento; expediente, título, descripción e URL de previsualización cuando publicados |
| Archivo del sitio municipal | 25 búsquedas por fecha + 427 detalles | 427 | 2011-07-06 a 2026-11-29 | 427/427 con fecha y enlace a documento; 361 identificados con código BOP, los restantes con ID estable de la página municipal |
| **Unión capturada** | **454 páginas/respuestas** | **452** | **2011-07-06 a 2026-12-03** | **452/452 con fecha** |

La unión no presentó duplicados por título y fecha. Los 25 avisos Gestiona conservaron las categorías y procedimientos originales. El archivo municipal no publica esos dos campos de forma estructurada; no se infirieron. Los 427 detalles de archivo expusieron un enlace adjunto. Todos los registros quedaron como `clase: pendiente` para la clasificación posterior.

El estado de captura informa `complete: true`, `truncated: false` y 452 filas. No hubo páginas fallidas, cortes, topes sin resolver ni ciclos. El archivo no devolvió resultados anteriores a 2011-07-06 dentro del intervalo consultado.

El [BOP general de Cáceres](https://bop.dip-caceres.es/bop/) publica otros anuncios del municipio, pero es una gazeta provincial general y queda fuera de esta captura; el archivo municipal dedicado ya enlaza sus documentos pertinentes. Los servicios independientes de contratación tampoco son parte del tablón municipal.

## Planeamiento y otros flujos

La sede enlaza la sección de Urbanismo y Vivienda desde su [página pública](https://serradilla.sedelectronica.es/info.0), pero al abrirla sin autenticación redirige a Identificación electrónica. La revisión de la web municipal tampoco encontró un inventario público fiable de proyectos ni de instrumentos de planeamiento vigentes. El archivo de avisos no es un feed de planeamiento. Por eso `proyectos.enabled: false` y `licencias.enabled: false`; no se generan proyectos o licencias inferidos. `schedule.enabled` queda desactivado y `geocode.jitter_missing` es `false`.

## Implementación y validación

- `anuncios.enabled: true` y `anuncios.board_url` apunta al tablón oficial Gestiona. El adaptador utiliza el lector compartido y une su resultado con el archivo municipal, aplicando búsquedas por fecha adaptativas al límite del portal.
- Las solicitudes son GET públicas de solo lectura. IDs Gestiona usan el ID de documento del lector compartido; el archivo usa el código BOP cuando existe y, si falta, un hash estable de la ruta del detalle municipal.
- Prueba determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_serradilla` — 4 pruebas, correcto.
- Captura en vivo: `municipio.anuncios_runner.update(manifest)` — `status: ok`, 452 filas, `truncated: false`.
