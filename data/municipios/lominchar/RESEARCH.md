# Lominchar — INE 45085

## Fuentes oficiales de anuncios

- [Tablón electrónico de la sede](https://lominchar.sedelectronica.es/board/) — Gestiona. El adaptador usa el lector compartido `municipio.gestiona_board.read_board`; respondió HTTP 200 y mostró el estado explícito «No se han encontrado elementos», con las columnas de anuncios y fecha de publicación. Capturado como lista vacía confirmada.
- [Archivo municipal del Tablón de Anuncios](https://www.ayuntamiento-de-lominchar.es/ayuntamiento/administracion-y-gestion/tablon-de-anuncios) — categoría oficial dedicada del sitio municipal. Se recorre su paginación `?start=4`, `?start=8` y `?start=12`, después cada página de detalle enlazada. La página de inicio también muestra un subconjunto del tablón, pero no se toma como lista completa porque el archivo dedicado publica el cuarto bloque histórico.
- [Avisos municipales](https://www.ayuntamiento-de-lominchar.es/ayuntamiento/avisos) — lista separada, con categoría original `Avisos`, también incorporada con su página de detalle. Tiene una entrada fechada `2024-01-09`.

No se filtran los títulos por categoría ni tema: el archivo incorpora avisos, bandos, tasas municipales, IBI y anuncios de actividades. Cada anuncio conserva URL propia, fecha de publicación publicada, texto de descripción y adjuntos cuando están disponibles. El archivo del tablón ofrece 13 registros, con fechas explícitas entre `2023-07-25` y `2023-11-28`; Avisos añade 1 registro de `2024-01-09`. No se publica expediente ni procedimiento en las tarjetas o detalles examinados; estos campos quedan vacíos. La categoría se conserva cuando la fuente la muestra (por ejemplo, `Avisos`). Los títulos y páginas de detalle constituyen evidencia de origen, junto con los enlaces directos de documentos.

### Captura local

Validación y captura ejecutadas con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`. El lector visitó 20 páginas: el tablón Gestiona, 4 páginas del índice municipal (inicio más offsets 4, 8 y 12), la lista Avisos y 14 detalles. Resultado: 14 anuncios deduplicados, 9 documentos adjuntos, `truncated: false`, `complete: true`. La salida se dejó en `/home/pablo/.local/state/homes-luna-municipios/jobs/lominchar/1/workspace/evidence/anuncios.jsonl` y `/home/pablo/.local/state/homes-luna-municipios/jobs/lominchar/1/workspace/evidence/anuncios_state.json` mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando al directorio `evidence/`. Los registros del archivo corresponden a `2023-07-25`, `2023-08-04`, `2023-08-07`, `2023-08-29`, cuatro entradas del `2023-09-01`, una del `2023-09-04`, dos del `2023-09-05`, `2023-10-17` y `2023-11-28`; Avisos aporta `2024-01-09`. Cada fecha concreta está registrada en JSONL.

La captura puede ser histórica: el tablón vivo de sede está vacío y el archivo dedicado del tablón llega a noviembre de 2023; la lista Avisos contiene una publicación posterior. El sitio municipal publica además Noticias, que no es el tablón ni una gaceta y no se mezcla en esta captura. El [Perfil del contratante](https://www.ayuntamiento-de-lominchar.es/ayuntamiento/administracion-y-gestion/perfil-del-contratante) es un servicio de contratación independiente. El [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) es un boletín provincial general, no un espejo municipal dedicado. Se pueden consultar para contexto, pero no forman parte de esta captura municipal.

## Planeamiento y otros pasos

La sección [Urbanismo municipal](https://www.ayuntamiento-de-lominchar.es/areas-y-servicios/urbanismo) no proporciona un inventario verificable de proyectos o expedientes. No se halló un feed municipal fiable de planeamiento; `proyectos.enabled` queda desactivado. No se infieren proyectos de ordenanzas ni de anuncios del tablón. No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). La programación también está desactivada y `geocode.jitter_missing: false`.

## Validación

`python -m unittest municipio.test_lominchar` pasa 3 pruebas, incluido un anuncio no urbanístico, el seguimiento de una segunda página del archivo y la preservación de una categoría publicada. La captura viva devolvió 14 filas pendientes de clasificación y confirmó lista completa en las fuentes accesibles.
