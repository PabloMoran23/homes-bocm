# Güevéjar: fuentes oficiales y cobertura

## Fuentes revisadas

- Tablón de anuncios de la sede electrónica Gestiona: <https://guevejar.sedelectronica.es/board/>. Consultado públicamente el 2026-12-06. La portada del tablón permite listar los anuncios activos y antiguos sin seleccionar categoría. Se usa el lector compartido `municipio.gestiona_board.read_board`, que sigue la paginación Wicket «Mostrar más» y conserva título, expediente, procedimiento, categoría, descripción, fechas y URL del documento cuando aparecen.
- Tablón municipal complementario: <https://ayuntamientoguevejar.com/tablon_anuncios.php>. El listado ofrece “Todos los tipos” y filtros expresos para Bando, Anuncio, Edicto, Convocatoria, Licitación, Resoluciones, Ofertas de empleo público, Subvención, Aviso, Avisos urgentes, Reuniones, Asambleas, Plazas temporales, Exposiciones públicas, Resoluciones de baremación, Concursos públicos y Otros. Se recorren todos los filtros además de la vista sin filtro, se deduplican por el ID estable del aviso y se visita cada ficha para recuperar descripción y documentos adjuntos.
- Las fichas municipales se enlazan desde <https://ayuntamientoguevejar.com/single_tablon_anuncio.php?id=59> como patrón público de detalle. Los ficheros enlazados se guardan como adjuntos con URL absoluta. No se restringe la captura por asunto.
- El sitio municipal enlaza el BOP de Granada en <https://bop.dipgra.es/publica/consulta-de-bops/>. El BOP general es una publicación provincial ajena a la captura municipal; no se consulta como feed municipal. Las publicaciones municipales replicadas en el tablón de la sede sí se incluyen.

## Captura de validación

Ejecución solicitada: `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`, el 2026-12-06. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Resultado: 65 avisos, todos `clase: pendiente`; 15 IDs pertenecen al tablón Gestiona y 50 al archivo municipal. Ninguna categoría se filtra.
- El estado informa 18 unidades de lectura: la lectura Gestiona y la vista municipal sin filtro más sus 17 filtros de tipo. Gestiona informó 1 clic Wicket. También se recorren fichas de detalle para extraer adjuntos; los fallos de página marcan la captura truncada. La categoría de publicación municipal se conserva tal como figura en la ficha/listado; los campos que no publica el sitio quedan ausentes.
- Fechas de publicación presentes: del 1998-11-19 al 2026-11-30. La sede aporta expediente y procedimiento en las filas donde se publican. El archivo municipal aporta categoría y descripción; 47 avisos capturados tienen adjuntos enlazados. No todas las fichas publican expediente o procedimiento.
- Cobertura parcial señalada en `anuncios_state.json` (`complete: false`): varias vistas municipales alcanzan el límite observado de 50 fichas y no exponen control de páginas. Se consultan todos los filtros oficiales accesibles y se conserva la unión, pero no se afirma que el archivo municipal completo esté agotado. El lector Gestiona no informó truncamiento.

## Planeamiento y otras fuentes

No se localizó un inventario municipal verificable de instrumentos de planeamiento vigentes ni una capa de proyectos publicados con geometría o fichas de expedientes. Por ello `proyectos.enabled` permanece en `false`; no se generan proyectos inventados a partir de avisos generales. `licencias.enabled` y `schedule.enabled` están desactivados y `geocode.jitter_missing` es `false`. La web enlaza BOP, BOJA y BOE como buscadores/publicaciones generales, no como archivo municipal dedicado adicional.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_guevejar` pasa. Las pruebas comprueban un aviso no urbanístico y la unión de filas paginadas del lector Gestiona con el tablón complementario.
