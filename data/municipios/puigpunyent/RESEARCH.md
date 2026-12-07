# Puigpunyent — INE 07045

Verificación y captura en vivo: 2026-12-06.

## Tablón municipal

Fuente oficial: https://puigpunyent.sedelectronica.es/board/ — Tauler d'anuncis de la Seu Electrònica municipal (Gestiona). La sede enlazada desde la web del Ajuntament se sirve en `puigpunyent.sedelectronica.es`. La portada del tablón carga 30 filas y ofrece el botón «Més publicacions», que hace una petición AJAX de Gestiona; se siguió esa página adicional hasta la respuesta que oculta el paginador. Visitas: 2 páginas de listado en total (1 carga inicial y 1 respuesta AJAX), 1 clic, 34 anuncios deduplicados. El lector compartido confirmó fin de listado (`truncated: false`, `complete: true`). No se encontraron enlaces ni controles de histórico/archivo en el tablón consultado; por tanto la cobertura es de los anuncios expuestos por el tablón y no de elementos retirados que la sede no ofrece.

Se capturan todas las categorías sin filtrar: 14 `Edictes`, 11 `Ordenances i reglaments`, 7 `Anuncis` y 2 `Ocupació pública`. También se preservan los procedimientos de origen: `Altres` (24), `Seleccions de Personal i Provisions de Llocs de treball` (4), `Campanyes d'Imatge i Promoció` (3), `Contractacions` (1), `Subvencions Sol·licitades a Una altra Administració` (1) y `Disposicions Normatives` (1). Cada fila conserva título, expediente, procedimiento, categoría, descripción, URL de vista del documento y fecha de publicación documentada. Las fechas presentes van de 2010-11-16 a 2026-11-20; no se publican fechas de fin porque la fuente no las expuso en estas filas. Ejemplo no urbanístico: `DECRET 2026-0483 [DECRET DE BATLIA LLISTAT DEFINITIU BORSA RESIDUS]`, categoría `Ocupació pública`, fecha 2026-11-20.

La web municipal enlaza a esta sede electrónica. No se halló un segundo tablón municipal o réplica oficial dedicada. El BOIB general y los servicios generales de contratación no se incorporan: no son espejos municipales del tablón. La página municipal de documentos de urbanismo (https://ajpuigpunyent.net/ca/arxius-i-documents/urbanisme) contiene carpetas y documentos de normativa/solicitudes, no un registro adicional de anuncios ni un inventario estructurado de expedientes de planeamiento.

## Planeamiento, licencias y programación

No se verificó un feed oficial municipal fiable de proyectos/expedientes de planeamiento; `proyectos.enabled` queda en `false`. La página de archivo documental permite consultar materiales de planeamiento, pero no ofrece un listado de expedientes con publicaciones/estado que pueda capturarse como proyectos. Se mantiene la cobertura normal de anuncios del tablón, que sí recoge anuncios urbanísticos cuando se publican allí. No se inventan registros, fechas ni coordenadas. Licencias y programación están desactivadas; `geocode.jitter_missing` es `false`.

## Evidencia y validación

Captura JSONL y estado del lector: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` dentro del directorio local de ejecución. La ejecución se hizo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`; resultado `status: ok`, 34 filas, 1 clic y lectura completa. Todas las filas nuevas quedan con `clase: pendiente` para clasificación posterior.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_puigpunyent -v`: 2 pruebas correctas. Cubren la conservación de un aviso de empleo no urbanístico y los campos de origen, además de la paginación AJAX y su condición de fin.
