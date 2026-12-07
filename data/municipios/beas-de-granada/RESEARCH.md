# Beas de Granada: fuentes oficiales y cobertura

## Fuentes incorporadas

1. Tablón vigente de la [Sede Electrónica de Beas](https://beasdegranada.sedelectronica.es/board/). El [portal municipal](https://beasdegranada.es/ayuntamiento/tablon-de-anuncios-00001) enlaza este tablón y redirige directamente a esa sede Gestiona. Se utiliza `municipio.gestiona_board.read_board`, que mantiene la sesión y sigue el botón «Más publicaciones» hasta el final.
2. Archivo municipal de [Anuncios](https://beasdegranada.es/participacion/anuncios/), que no es el tablón vigente: el propio portal ofrece dos publicaciones históricas con enlaces a sus páginas y PDF. El adaptador recorre los enlaces de artículos y las páginas siguientes expuestas por la lista, y reúne títulos, fecha publicada, enlace al artículo y adjuntos. La unión se deduplica frente al tablón por título y fecha cuando ambos están presentes.

El portal actual muestra el [Plan de Ordenación Urbana](https://beasdegranada.es/ayuntamiento/plan-de-ordenacion-urbana/), pero el único fichero está rotulado «PLAN DE ORDENACIÓN URBANA DE BEAS DE GRANADA (de Prueba)» y su URL/nombre de fichero identifica AGRON. No es evidencia fiable de un instrumento de Beas ni de un feed de planeamiento; por eso `proyectos.enabled: false`. Las solicitudes se mantienen desactivadas (`licencias.enabled: false`) porque no se encontró un registro fiable de licencias concedidas. `schedule.enabled` y `geocode.jitter_missing` se dejan en `false`.

## Captura en vivo

Ejecutada con el intérprete indicado mediante `municipio.anuncios_runner.update` y `manifest._output_dir` en `evidence/`.

- `evidence/anuncios.jsonl`: 10 registros, todos en estado `pendiente` para clasificación posterior.
- `evidence/anuncios_state.json`: `complete: true`, `truncated: false`, `clicks: 0`.
- Páginas solicitadas: 1 página del tablón, 1 página de índice del archivo y 2 páginas de detalle del archivo (4 URL públicas en total). El tablón mostró 8 filas; no expuso botón de paginación en esta lectura. La lista histórica expuso 2 artículos y no expuso página siguiente.
- El tablón proporcionó título, URL de documento, fecha de publicación, expediente, procedimiento, categoría y descripción. Las fechas explícitas fueron `2025-01-20`, `2026-10-09`, `2026-11-25` y `2026-12-03`; los documentos se enlazan mediante sus URL `preview-document`.
- El archivo aportó 2 anuncios adicionales: convocatoria de empleo (no urbanismo), publicada `2023-06-30`, y periodo de información pública ambiental, publicado `2023-06-29`. Ambos incluyen enlace oficial de descarga PDF. La fecha más antigua documentada en la captura es `2023-06-29`; la más reciente, `2026-12-03`.
- No se observaron páginas fallidas, bucles ni topes. No se filtraron anuncios por tema, categoría ni fecha. No hubo que inferir fechas.

## Fuentes comprobadas y límites

- El enlace municipal «Tablón de anuncios» se comprobó y resuelve a la sede Gestiona actual; también se comprobó el enlace del mismo tablón en el pie del portal. El archivo «Anuncios» es una segunda lista oficial, incorporada aunque esté alojada en el portal web municipal.
- Se comprobó el antiguo URL municipal alojado bajo Diputación, `https://sedebeasdegranada.dipgra.es/opencms/opencms/sede` (también probado por HTTP). Actualmente redirige a una página de error HTTP 404. La sede municipal actual y el archivo público anterior se comprobaron como alternativas oficiales accesibles. El endpoint retirado no se incluye como fuente activa; no se puede certificar desde él un histórico adicional que ya no esté publicado en las fuentes actuales.
- El [BOP de Granada](https://bop.dipgra.es/) es el boletín provincial general, no un archivo dedicado a Beas, por lo que queda fuera de esta captura. Algunos anuncios del municipio incluyen sus documentos del BOP como adjuntos en el tablón municipal. El [perfil de contratante](https://beasdegranada.es/ayuntamiento/perfil-del-contratante/) remite a contratación independiente y también queda fuera del alcance del tablón municipal.
- La captura cubre todas las filas visibles del tablón actual y las entradas que el sitio ofrece en su archivo municipal; no pretende reconstruir publicaciones retiradas que no aparezcan en las fuentes oficiales públicas actualmente disponibles.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_beas_de_granada` ejecutó 3 pruebas correctamente: aviso laboral, descubrimiento de paginación del archivo y lectura de dos páginas Gestiona sin filtros.
