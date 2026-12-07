# Láncara — INE 27026

Verificación y captura pública: 6 de diciembre de 2026.

## Tablón municipal oficial

- Inicio de la sede electrónica: https://lancara.sedelectronica.gal/info.0
- Tablón dedicado: https://lancara.sedelectronica.gal/board
- Réplica documental oficial: https://www.deputacionlugo.gal/gl/temas/emprego/reforzo_emprego2025/listaxe_postos ofrece listados provinciales del programa de empleo y enlaza la sede municipal, pero no es un tablón municipal ni un archivo dedicado; por ello no se añade como fuente de anuncios.

La portada enlaza expresamente «Taboleiro de anuncios» a `/board`. El tablón oficial usa el listado `AdvertisementBoardListPanel`, inicialmente con el selector «Todos», y ofrece Documento, Expediente, Procedemento, Categoría, Descrición y Data de Publicación. Cada fila enlaza al documento/preview oficial con identificador UUID. La paginación se realiza con el botón «Máis» mediante AJAX Wicket con sesión/cookie; se leyó una página inicial y se siguió una respuesta AJAX. La segunda respuesta no ofreció otro botón «Máis», así que el listado expuesto acabó sin truncamiento. No se aplica filtro de asunto, fecha o categoría. El elemento del menú «Arquivo» es un trámite del catálogo, no un archivo histórico del tablón. El listado puede contener avisos antiguos todavía expuestos (el más antiguo en esta captura está fechado 2025-01-01); no se encontró un archivo histórico separado.

Captura viva: **19 avisos únicos**, 1 página inicial + 1 página AJAX; `clicks: 1`, `truncated: false`, `complete: true`. Cada uno de los 19 registros expone categoría, procedimiento, descripción, expediente, fecha de publicación y URL propia. Las fechas explícitas abarcan **2025-01-01 a 2026-11-28**. Las URLs de registro enlazan al preview del documento municipal; no se infieren fechas de fin ni contenido que no figure en la fila. Hay documentos de empleo, actividades/cursos, informes/certificados, modificaciones presupuestarias y planificación presupuestaria. Se conserva literalmente la categoría y procedimiento de la sede. Las nuevas capturas del pipeline quedan como `clase: pendiente`.

El tablero es la fuente municipal de anuncios para todas las materias, incluidos los anuncios urbanísticos que se publiquen en él. La sección de la sede «Urbanismo e Vivenda» lleva a trámites y servicios, no a un inventario verificable de proyectos/instrumentos o expedientes de planeamiento; la búsqueda en la web institucional https://www.concellodelancara.com/gl y sus enlaces de urbanismo no reveló otro feed municipal fiable. Por ello `proyectos.enabled: false`; no se generan proyectos desde trámites ni desde anuncios. Licencias y calendario también quedan desactivados; no se ha verificado un registro de concesiones. `geocode.jitter_missing` permanece `false`.

El BOP general de Lugo publica avisos y otros anuncios que mencionan Láncara pero no es el tablón municipal ni un archivo municipal dedicado, y queda fuera de esta captura. Lo mismo aplica a servicios generales e independientes de contratación. La Deputación también conserva publicaciones de programas de empleo de alcance provincial en el listado enlazado arriba; no es una réplica del tablón de anuncios municipal. La sede municipal indica que algunas convocatorias también se anuncian en su tablón; esos actos se capturan desde el propio tablero.

## Implementación y evidencia

`municipio.adapters.lancara:LancaraAyuntamientoAdapter` procesa las filas sin filtrar, sigue el paginador AJAX respetando la sesión, deduplica por identidad UUID de documento y detiene con `truncated: true` ante límites, ciclos, errores o una página intermedia sin registros interpretables. Los identificadores son hashes deterministas del host y UUID. La captura del runner está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los enlaces conservan URLs HTTPS públicas de la sede. El manifest declara la fuente oficial y fija INE `27026`, Lugo y Galicia.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_lancara -v`: **2 pruebas correctas**, incluyendo un aviso de personal no urbanístico con metadatos de catálogo y paginación de varias páginas con deduplicación. `municipio.anuncios_runner.update` con `manifest._output_dir` en el directorio `evidence/`: `status: ok`, 19 filas, 1 clic, `truncated: false`; la captura está completa respecto al listado que expone la sede.
