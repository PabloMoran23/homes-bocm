# Chozas de Canales: fuentes y captura

Revisión y captura en vivo: 2026-12-07.

## Anuncios municipales

Se consultaron las tres listas oficiales que exponen publicaciones municipales:

1. [Tablón de la Sede Electrónica](https://chozasdecanales.sedelectronica.es/board/), servido por Gestiona. Se usa el lector compartido `municipio.gestiona_board.read_board`; la sede devolvió 7 anuncios y no presentó control de carga adicional (0 clics AJAX). Fechas explícitas: 2025-01-17 a 2026-11-20 (7/7). El catálogo publicado aporta categoría en los 7 registros (`Anuncios`: 6; `Empleo Público`: 1) y procedimiento en los 7.
2. [Tablón de anuncios municipal](https://aytochozasdecanales.es/tablon-de-anuncios/), archivo documental del Ayuntamiento. La página expuso 40 filas y no ofreció enlace de paginación. Se conservaron los 40 documentos; 31 indican fecha, entre 2022-09-27 y 2024-06-24. No publica categoría ni procedimiento en esa tabla. Cada registro conserva el PDF como URL y adjunto.
3. [Bandos y Anuncios del portal municipal](https://aytochozasdecanales.es/), widget de publicaciones con paginación. Se recorrieron 20 páginas del índice (77 publicaciones enlazadas) y se visitaron sus 77 páginas de detalle. Una publicación se deduplicó con el archivo por URL del documento; quedan 76 registros de esta fuente en la unión. Las 76 tienen fecha explícita, entre 2020-10-11 y 2026-11-26; 66 ofrecen adjuntos. Se capturó el texto disponible de cada publicación, incluidos avisos y publicaciones no urbanísticas, sin filtros por tema.

La captura combinada escribió 123 avisos con IDs únicos. Las fuentes y todas las páginas respondieron; `anuncios_state.json` registra `complete: true`, `truncated: false` (19 avances de página en total). El periodo documentado en la unión va de 2020-10-11 a 2026-11-26. Las fechas sin publicar en la tabla de archivo se dejaron vacías. La categoría y procedimiento originales se conservan cuando existen en el tablón Gestiona; las otras dos páginas no los ofrecen.

El portal municipal enlaza además con el [Boletín Oficial de la Provincia de Toledo](https://www.diputoledo.es/) y con el perfil de contratante. No se incorporan los números generales del BOP ni el servicio de contratación independiente: ninguno es un tablón municipal dedicado. El aviso o PDF municipal que enlaza a esos servicios sí permanece en las fuentes municipales capturadas.

La página de archivo solo expone las 40 filas indicadas, fechadas entre 2022 y 2024; no muestra controles de archivo anterior. No se afirma cobertura de avisos históricos que el portal no expone en esas páginas. La lectura completa se refiere a las listas y páginas accesibles descritas.

## Planeamiento y proyectos

El Ayuntamiento mantiene el [inventario de Planeamiento Urbanístico](https://aytochozasdecanales.es/servicios/urbanismo/planeamiento-urbanistico/), una página municipal dedicada con documentos enlazados de las Normas Subsidiarias, instrumentos de desarrollo y sectores. También informa que el Plan de Ordenación Municipal está en tramitación. El adaptador deja `proyectos.enabled: true` y escribió 343 documentos enlazados en `evidence/proyectos.jsonl`; cada registro conserva la página fuente y la URL oficial del documento. Los documentos no acreditan una fecha de publicación ni geometría en esa lista, por lo que no se inventan.

`licencias.enabled` y `schedule.enabled` permanecen desactivados; `geocode.jitter_missing` es `false`.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_chozas_de_canales` ejecutó 5 pruebas correctamente. La captura en vivo se hizo con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`; devolvió 123 avisos, sin truncamiento. Los archivos de evidencia local son `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/proyectos.jsonl`.
