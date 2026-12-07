# Mondoñedo — INE 27030

Verificación en vivo y captura local: 2026-12-05.

## Tablón municipal

Fuente oficial: [Tablón de anuncios de la sede electrónica de Mondoñedo](https://mondonedo.sedelectronica.gal/board/). La sede se identifica como esPublico Gestiona; el inicio oficial también enlaza el tablón. Se configuró el lector Gestiona compartido con `anuncios.enabled: true` y esa URL oficial.

La captura anónima recorrió dos solicitudes: la página inicial (`/board/`) y una llamada Wicket AJAX «Mostrar más» (`/?x=…`). La segunda respuesta oficial ocultó el control de paginación, confirmando el final. Se obtuvieron **10 anuncios**, **1 clic**, `truncated: false`, 10 IDs distintos y 10/10 fechas de publicación explícitas. No se encontró una página pública separada de archivo ni un control de anuncios expirados; el formulario visible solo permite buscar por descripción. No se consultaron categorías, materias ni intervalos de fecha como filtros.

La unión contiene todos los documentos mostrados: 6 de empleo público, 3 avisos generales y 1 publicación de presupuesto. Fechas observadas: 2026-11-30 (2), 2026-11-17 (1), 2026-10-21 (1), 2026-10-14 (1), 2026-09-28 (4) y 2024-12-27 (1). Los expedientes disponibles son 1205/2026, 879/2026, 1174/2026, 1013/2026, 830/2026 y 727/2024. Las dos instancias del expediente 830/2026 tienen UUID y URL de documento diferentes y se conservaron como anuncios distintos. Cada registro conserva título, expediente, procedimiento, categoría, descripción, fecha, UUID estable de Gestiona y URL absoluta a su vista previa. La sede no expone fecha de fin ni adjuntos directos en las filas listadas.

La carpeta `evidence/` conserva la salida de `municipio.anuncios_runner.update` (`anuncios.jsonl`, `anuncios_state.json`) y las dos respuestas HTML consultadas (`board_page_1.html`, `board_page_2.html`). La fuente confirmó lectura completa; no se detectó una página fallida ni un límite alcanzado. Los anuncios que citan el BOP siguen capturados desde el tablón municipal. El BOP general provincial y la contratación independiente no son fuentes del tablón municipal y no se reportan como feeds omitidos.

## Planeamiento / salida de proyectos

La Xunta ofrece un documento oficial identificable para el PXOM de Mondoñedo en [SIOTUGA](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/MONDONEDO/documents/28005no001.pdf). La orde publicada en el DOG identifica la aprobación definitiva del Plan xeral de ordenación municipal; indica aprobación el 2016-06-13 y publicación el 2016-10-06. El registro autonómico lo identifica como RPG/00034/2017. Se conserva un registro de proyecto separado del tablón, con geometría y coordenadas vacías; la publicación cartográfica no está verificada. La extracción en vivo respondió con PDF (`%PDF-`) y escribió un registro en `evidence/proyectos.jsonl`.

Esto es una salida normal de planeamiento oficial, no un inventario de obras o de todas las modificaciones urbanísticas posteriores. Se habilita `proyectos` por el PXOM verificable. No se verificó un registro público fiable de licencias concedidas; `licencias.enabled` queda desactivado. No se habilita agenda; `schedule.enabled` y `geocode.jitter_missing` son `false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mondonedo`: 4 pruebas correctas. Cubren fechas e identidad del PXOM, anuncios no urbanísticos, metadatos/fechas y paginación/deduplicación del lector Gestiona con páginas simuladas deterministas.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: `status=ok`, 10 filas, 1 clic, `truncated=false`.
- Extracción de planeamiento en vivo: 1 fila oficial, `publication_ready=false` por falta de geometría verificada.
