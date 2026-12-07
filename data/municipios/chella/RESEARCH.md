# Chella — INE 46107

## Fuentes oficiales y cobertura

- Tablón municipal oficial, sede Gestiona: <https://chella.sedelectronica.es/board/>.
- Portada y ficha de sede: <https://chella.sedelectronica.es/info.0>.
- Web municipal: <https://www.chella.es/>.

El manifest fija el tablón oficial de Gestiona y activa el lector compartido, que conserva todos los anuncios sin filtrar por materia y mantiene título, expediente, procedimiento, categoría, descripción, fechas explícitas y enlace oficial del documento. La portada de la sede muestra una selección de publicaciones y un botón «Más publicaciones» que conduce al tablón; se captura el tablón completo, no esa vista reducida. En la lectura del 6 de diciembre de 2026 el tablón respondió con seis filas y no ofreció control «Mostrar más», por lo que la lectura actual terminó sin paginación ni truncamiento. No se encontró una sección de archivo histórico en la sede; el tablón Gestiona expone los anuncios publicados actualmente.

El Boletín Oficial de la Provincia de Valencia es un boletín provincial general, no un espejo municipal dedicado, y queda fuera de esta captura. La sede enlaza el perfil del contratante como servicio separado, que tampoco forma parte del tablón. Estos enlaces son útiles para consulta: <https://bop.dival.es/> y <https://contrataciondelestado.es/>.

La web municipal no proporcionó un inventario actual verificable de instrumentos de planeamiento o proyectos urbanísticos. Por ello `proyectos.enabled` permanece desactivado; no se transforma el tablón general en un feed de planeamiento. `licencias.enabled` y `schedule.enabled` están desactivados y no se generan coordenadas.

## Captura y metadatos observados

Lectura real mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: seis anuncios, cero clics de paginación, `truncated=false` (`complete=true`). La muestra observada incluye la modificación presupuestaria definitiva publicada el 2026-12-04, un edicto de declaración de herederos publicado el 2026-11-20, presupuesto 2026 publicado el 2026-01-23, listado de jurado publicado el 2025-01-16 y anuncios de ordenanza/urbanismo publicados el 2020-02-27. Los registros incluyen expediente, procedimiento, categoría y descripción cuando aparecen en la tabla. No se atribuyen fechas no mostradas por la fuente.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_chella`: prueba un anuncio no urbanístico con sus metadatos de catálogo y dos páginas simuladas del mecanismo Gestiona «Más publicaciones».
