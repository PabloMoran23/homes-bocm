# Villanubla — INE 47217

Investigación y captura verificable: 6 de diciembre de 2026.

## Fuentes de anuncios y alcance

- Tablón oficial de la sede electrónica (Gestiona): https://villanubla.sedelectronica.es/board/
- Inicio y catálogo de servicios de la sede: https://villanubla.sedelectronica.es/info.0
- Servicio compartido `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y la URL oficial del tablón.

La respuesta pública del tablón devolvió HTTP 200 (`text/html;charset=utf-8`, 31.819 bytes). La lectura en vivo recorrió una página, no necesitó pulsar «Mostrar más» y devolvió **4 anuncios**, sin truncamiento. No hubo filas repetidas. El HTML de esa respuesta se conserva como `evidence/villanubla-board-page-1.html`; el runner conservó la captura normalizada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La sede muestra un único listado de tablón en inicio y `/board/`. El índice público de `info.0` lista servicios municipales y un widget de tablón. Una petición directa de comprobación a `info.0` devolvió un bucle de redirección HTTP 302; el tablón dedicado sí respondió públicamente y se recorrió en vivo. No se encontraron enlaces ni controles de archivo, histórico o anuncios anteriores en la página del tablón. Por ello, `complete: true` significa que el listado público vigente que expone Gestiona se leyó entero; no acredita un histórico de anuncios retirados que la plataforma no expone en esta vista. No se halló un segundo tablón municipal o réplica oficial dedicada que ampliara este listado.

Se conservaron los cuatro avisos independientemente de materia: un anuncio de planeamiento; dos avisos de empleo público; y el programa de gestión de colonias felinas. Las fechas explícitas de publicación fueron 2026-12-01 para tres avisos y 2026-07-29 para el restante. Todos ofrecen expediente, categoría, procedimiento, descripción y enlace de vista previa del documento. El tablón no publicó fecha de fin ni enlaces de adjuntos separados en las celdas capturadas. Los datos se mantienen sin completar metadatos ausentes; los avisos se registran como `clase: pendiente`.

URLs oficiales documentales observadas:

- https://villanubla.sedelectronica.es/preview-document/7f0e1091-62ee-49f3-ae79-e34bd39c1adc
- https://villanubla.sedelectronica.es/preview-document/4a9be93e-9e19-48d6-a0fa-09c8c2a95b99
- https://villanubla.sedelectronica.es/preview-document/35e72db2-26aa-4be9-9487-6fe553eacc0f
- https://villanubla.sedelectronica.es/preview-document/f2d7011d-3ad6-4271-ae01-3f0710108d69

El Boletín Oficial de la Provincia de Valladolid está alojado por la Diputación en https://bop.sede.diputaciondevalladolid.es/ . Es un boletín provincial general, sin un archivo o tablón dedicado exclusivamente a Villanubla identificado en la consulta. Se considera una vía complementaria de publicación legal, pero no se mezcla en la captura municipal ni su ausencia se cuenta como fallo del tablón. El perfil independiente de contratación tampoco forma parte de este alcance.

## Planeamiento, licencias y tareas

La sede incluye el trámite/categoría «Urbanismo y Vivienda» y el tablón publica avisos de planeamiento, pero no se verificó un inventario oficial independiente y consultable de expedientes o proyectos. Por esa razón `proyectos.enabled: false`; la cobertura de avisos de urbanismo sí queda en la captura completa del tablón, sin presentarla como inventario de proyectos. No se encontró un registro público fiable de licencias concedidas, así que `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villanubla -v`: **2 pruebas correctas**. Se validan metadatos de un aviso no urbanístico y paginación con deduplicación del lector Gestiona ante una respuesta de varias páginas.

Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 4 filas, 0 clics, `truncated=false`.
