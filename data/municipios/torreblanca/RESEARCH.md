# Torreblanca: fuentes y cobertura

## Tablón municipal

- Fuente oficial configurada: [Tablón de anuncios de la Sede Electrónica de Torreblanca](https://torreblanca.sedelectronica.es/board/).
- La página es la lista oficial Gestiona. Se lee con `municipio.gestiona_board.read_board`; el manifest activa `anuncios.enabled` y fija la URL oficial. Cada registro conserva el ID estable de Gestiona, título, enlace absoluto al documento/preview, expediente, procedimiento, categoría y descripción tal como aparecen en la tabla. El lector conserva las fechas acreditadas por la página en ISO.
- Enlaces institucionales útiles: [Sede electrónica](https://torreblanca.sedelectronica.es/) y [Portal de transparencia](https://torreblanca.sedelectronica.es/transparency). La transparencia presenta apartados de publicidad activa y no es una segunda lista general de avisos; no se agrega como feed de anuncios.
- La página observada no ofrecía control de paginación ni un archivo separado. Se consultó la lista completa expuesta en `/board/`; la captura live finalizó sin errores ni truncamiento. No se encontró una réplica municipal oficial en Diputación con tablón o archivo dedicado. No se añade el BOP de Castellón general ni la Plataforma de Contratación del Sector Público, que son feeds separados y no espejos del tablón municipal.

## Captura live

Ejecutada con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, llamando `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`.

- Resultado: `status=ok`, 14 avisos, 0 clics AJAX, `truncated=false`, estado completo.
- Páginas: 1 lista del tablón (`https://torreblanca.sedelectronica.es/board/`), sin llamadas a páginas siguientes. El HTML de respuesta confirmó 14 filas; no apareció «Mostrar más».
- Categoría original: 10 `Anuncios`, 3 `Empleo Público`, 1 `Ordenanzas y reglamentos`.
- Fechas de publicación explícitas: 14/14; rango `2013-06-20` a `2026-12-02`. El lector no inventa fechas de fin cuando no las muestra el tablón.
- Metadatos de tabla presentes en los 14 registros: título, URL de documento, expediente, procedimiento, categoría, descripción y fecha. El tablón ofrece preview oficial de documentos; no expone enlaces adjuntos separados en las filas. Los registros capturados permanecen pendientes de clasificación.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La captura solo acredita lo que la sede expone actualmente en su lista. No hay archivo general identificado; si el ayuntamiento proporciona después un archivo oficial del tablón, debe añadirse como segunda fuente y deduplicarse por documento estable.

## Planeamiento y resto de configuración

- `proyectos.enabled=false`: no se verificó un feed municipal fiable de proyectos o trámites de planeamiento. La [Generalitat Valenciana publica datos/cartografía de planeamiento](https://dadesobertes.gva.es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-clasificacion-urbanistica), útil como referencia espacial/urbanística, pero no es un registro de nuevas publicaciones municipales que permita mantener el inventario de actuaciones. La existencia de las Normas Subsidiarias vigentes no sustituye a un feed de expedientes.
- `licencias.enabled=false`: no se verificó una lista pública municipal fiable de licencias concedidas.
- `schedule.enabled=false`; `geocode.jitter_missing=false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_torreblanca` ejecutó 2 pruebas correctamente. Las pruebas cubren metadatos de un anuncio de empleo (no urbanismo) y una respuesta paginada de dos páginas usando el lector común.
