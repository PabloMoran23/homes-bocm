# Ceclavín: fuentes y cobertura

Captura comprobada el **2026-12-06** mediante acceso público de solo lectura.

## Anuncios

Se consultan las dos listas oficiales dedicadas al municipio:

1. [Tablón de la sede electrónica de Ceclavín](https://ceclavin.sedelectronica.es/board/), plataforma Gestiona. Se usa el lector compartido `municipio.gestiona_board.read_board`, que siguió «Mostrar más» hasta el final. Visitadas la página inicial y 2 respuestas AJAX (3 respuestas en total); recuperados **21 avisos**, sin truncamiento. Los registros exponen título, descripción, expediente, categoría, procedimiento y fecha de publicación; los 21 tenían fecha explícita, entre **2026-01-07** y **2026-11-20**. Categorías originales: «Ayudas y Subvenciones» (15), «Anuncios» (6). Procedimientos originales: «Concesión de Subvenciones» (11), «Procedimiento Genérico» (5), «Subvenciones Solicitadas a Otra Administración» (3), «Elecciones» (1) y «Derechos y Deberes Retributivos» (1). Se conserva el enlace de vista previa de cada documento.
2. [Tablón de Anuncios del Ayuntamiento de Ceclavín](https://www.ceclavin.es/tablon-de-anuncios/), archivo de publicaciones del propio ayuntamiento en su portal municipal. La lista expuso **100 entradas**, desde **2022-04-19** hasta **2026-12-04**; se visitó la lista y los 100 enlaces de detalle. Cada detalle ofreció un enlace al documento publicado en el BOP de Cáceres. No se mostró paginador ni controles de página; la comprobación de las URL públicas del paginador Liferay tampoco produjo resultados distintos, por lo que se capturó todo el archivo expuesto por la fuente. Las fichas publican título y fecha; no muestran categoría ni procedimiento. No se inventaron esos campos. Cada registro conserva además la URL del tablón, del detalle y del adjunto oficial.

La unión contiene **121 avisos con IDs únicos** (21 de Gestiona y 100 del archivo del tablón municipal). No hubo duplicados por título y fecha entre las dos listas. Las 121 filas tienen título y fecha explícita; las 100 fichas archivadas tienen un adjunto enlazado al documento oficial del BOP. La evidencia de la ejecución local está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el estado informa `complete: true`, `rows: 121` y `clicks: 2` (peticiones «Mostrar más» de Gestiona).

El [BOP de Cáceres](https://bop.dip-caceres.es/) se conserva como destino de los documentos enlazados por el tablón municipal. No se rastrea el boletín provincial general ni servicios de contratación independientes: no son tablones municipales dedicados.

## Planeamiento, licencias y agenda

No se verificó un inventario o feed municipal fiable y separado de planeamiento; por eso `proyectos.enabled` permanece en `false`. Las publicaciones urbanísticas que aparecen en las listas oficiales se incluyen en la captura general de anuncios. `licencias.enabled` y `schedule.enabled` están desactivados, y `geocode.jitter_missing` es `false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ceclavin` ejecutó 3 pruebas correctamente. La captura en vivo se realizó con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`; devolvió `status: ok`, 121 avisos y `truncated: false`.
