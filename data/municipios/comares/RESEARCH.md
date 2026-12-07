# Comares — INE 29044

Investigación y captura: 6 de diciembre de 2026.

## Anuncios oficiales

Fuente oficial consultada: [tablón de anuncios de la Sede Electrónica de Comares](https://comares.sedelectronica.es/board/). La sede identifica el sitio como “Sede Electrónica de Comares” y el tablón como “Tablón de anuncios”. El listado público contiene un formulario de búsqueda y una tabla única; no muestra control «Mostrar más», paginación ni enlace a archivo histórico. La primera carga ya devuelve las siete filas actuales. Se recorrió el tablón completo con el lector Gestiona compartido, sin filtros por materia, categoría o fecha. No se halló un segundo tablón municipal ni un archivo del tablón enlazado desde esta página. El sitio oficial del ayuntamiento https://www.comares.es/ respondió HTTP 202 sin contenido en esta revisión; no se encontró allí una lista de anuncios alternativa verificable.

Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: **7 anuncios**, `clicks: 0`, `complete: true`, sin páginas fallidas. Categorías originales: «Órganos de gobierno» (1), «Anuncios» (5) y «Bandos» (1). Procedimientos: Convocatoria de El Pleno, Procedimiento Genérico, Padrón Municipal de Habitantes, Varios y Padrón Fiscal. Cada registro conserva URL HTTPS oficial al documento, título, expediente, descripción, categoría, procedimiento y fecha de publicación documentada. Fechas observadas: 2026-12-04, 2026-12-02, 2026-11-19, 2026-11-05, 2026-09-23, 2026-05-22 y 2026-04-01. No se atribuyen fechas de fin.

La sede enlaza además al [Perfil de contratante](https://comares.sedelectronica.es/contractor-profile-list), que es un servicio dedicado distinto, y los avisos pueden referirse a publicaciones del [BOP de Málaga](https://www.bopmalaga.es/). No se incluyen esos feeds por separado: el BOP provincial general y el servicio independiente de contratación no son el tablón municipal ni un espejo dedicado del mismo. Se menciona el perfil de contratante como enlace útil; el tablón sí captura cualquier aviso municipal que publique referencias o documentos sobre contratación.

## Planeamiento y otros módulos

La investigación no encontró un inventario oficial municipal fiable de instrumentos, expedientes o proyectos de planeamiento que permita alimentar el resultado ordinario de proyectos. Por ello `proyectos.enabled: false`. La sede Gestiona y el tablón se conservan como fuente de anuncios, incluidos los que puedan ser de urbanismo, pero no se convierten avisos de exposición en un inventario de planeamiento. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` quedan desactivados.

## Comprobaciones

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_comares -v`: correcto (2 tests: aviso no urbanístico con metadatos de origen y paginación con deduplicación).

Captura local requerida ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 7 filas, completa. No se escribieron servicios externos.
