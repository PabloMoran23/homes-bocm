# Andosilla — INE 31015

## Tablón municipal

Fuente oficial: [Tablón municipal de anuncios](https://andosilla.sedelectronica.es/board/), enlazado desde la [web oficial del Ayuntamiento](https://andosilla.net/). Gestiona comparte este tablón en su sede electrónica. La captura usa el lector común `municipio.gestiona_board`; no aplica filtros de texto, asunto, categoría o fecha.

Captura en vivo del 2026-12-06 mediante `municipio.anuncios_runner.update`, con el directorio de salida fijado a `evidence/`:

- 15 anuncios leídos; estado `complete: true`, `truncated: false`.
- 2 respuestas/páginas visitadas: la página inicial del tablón y una respuesta AJAX de «Mostrar más» (1 clic). No se ofreció un control de archivo/histórico separado en el tablón ni en la navegación municipal revisada.
- Categoría original: `Anuncios` en los 15 registros.
- Procedimiento original conservado en los 15: Procedimiento Genérico (4), Modificaciones Presupuestarias (2), Peticiones de Espacios y Recursos (2), Padrón Fiscal (2), Declaraciones de Alteración Catastral de un Bien Inmueble (1), Convocatoria de El Pleno (1), Elaboración y Aprobación del Presupuesto (1), Contrataciones. (1) y Pagos (1).
- Fecha de publicación explícita en 15/15, desde 2026-10-19 hasta 2026-12-04. No se asignaron fechas finales: la lista no las proporciona. Expediente y descripción aparecen en 15/15.
- Cada URL capturada apunta a la ficha pública `preview-document` de Gestiona; la ficha revisada expuso vista PDF y descarga. La identidad estable la calcula el lector compartido con el host y el UUID del documento.

Evidencia conservada en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y las respuestas HTML originales `evidence/board-response-01.html` y `evidence/board-response-02.html`. La primera contiene el listado inicial y la segunda el resultado del único «Mostrar más».

No se encontró otro tablón municipal o archivo municipal oficial enlazado. La web muestra contenidos informativos/noticias y un acceso al Portal de Transparencia, pero no un segundo boletín de anuncios. El Boletín Oficial de Navarra es un boletín provincial general, no un espejo municipal dedicado; no se incorpora como fuente de esta captura.

## Planeamiento, licencias y calendario

No se verificó un inventario oficial actualizado de expedientes de planeamiento o proyectos urbanísticos, por lo que `proyectos.enabled: false`. La página municipal de transparencia titulada «Planta biometano» informa sobre una instalación concreta, pero no ofrece un feed fiable de anuncios o expedientes de planeamiento. `licencias.enabled: false` y `schedule.enabled: false`; no se encontró un registro municipal de licencias ni una agenda de sesiones utilizable para estas capturas. `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_andosilla` ejecutado correctamente: 2 pruebas, incluyendo un anuncio no urbanístico con sus metadatos y una lectura paginada con deduplicación. La captura local solicitada terminó con 15 filas y completa.
