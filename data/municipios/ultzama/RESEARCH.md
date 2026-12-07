# Ultzama — INE 31236

## Fuentes oficiales comprobadas

- [Tablón de anuncios de la sede electrónica (Gestiona)](https://ultzama.egoitzaelektronikoa.eus/board/) — HTTP 200. La sede oficial está enlazada desde el sitio municipal y los enlaces de documentos de sus publicaciones usan el dominio `ultzama.egoitzaelektronikoa.eus`.
- [Transparencia, archivo municipal](https://ultzama.eus/es/transparencia) — HTTP 200. Incluye dos archivos paginados independientes: `posts-page` (36 páginas) y `documents-page` (59 páginas). Se recorrieron todas las páginas accesibles de ambos listados, sin filtrar por etiquetas o materias.
- [Información municipal sobre la sede electrónica](https://ultzama.eus/es/seccion/tramites/sede-electronica-para-realizar-tramites-online) — enlaza la sede como canal oficial.
- [Boletín Oficial de Navarra](https://bon.navarra.es/es/boletines) — fuente oficial útil para publicaciones legales. Es el boletín general de Navarra, no un espejo municipal dedicado; queda fuera del capture municipal.

No se encontró un espejo dedicado de Ultzama alojado por una diputación. Tampoco se incorporó un servicio general de contratación independiente.

## Captura y cobertura

Captura en vivo del 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir = evidence/`:

- Estado `ok`, `complete: true`, `truncated: false`.
- 955 avisos deduplicados: 13 de la sede Gestiona activa y 942 de los dos archivos municipales.
- 93 páginas adicionales visitadas en los archivos (36 páginas del archivo de publicaciones y 59 del archivo de documentos, compartiendo la página inicial). La lectura Gestiona no necesitó pulsar «Mostrar más» (`clicks: 0`).
- Todos los 955 registros tienen fecha de publicación explícita. El archivo municipal cubre fechas de 2016-07-06 a 2026-12-01; la sede activa, de 2026-02-16 a 2026-12-02.
- El archivo municipal presenta etiqueta de categoría en 857 registros; se conservan todas las etiquetas originales. La categoría no se fabrica en los 85 registros sin ella. Los avisos Gestiona conservan título, URL de documento, expediente, procedimiento, categoría, descripción y fechas cuando los publica la sede.
- Cada aviso de archivo conserva su URL municipal individual, título, fecha documentada y etiquetas; esa URL lleva a la página oficial del aviso y sus enlaces de documentos. No se fabrican fecha de fin ni expediente cuando el listado no los publica.

La captura incluye todas las materias que aparecen en los tablones y archivos, por ejemplo empleo, acuerdos, normas y avisos. Los nuevos registros quedan como `pendiente` para clasificación posterior.

## Planeamiento y otras capacidades

La transparencia municipal es un archivo de publicaciones, no un inventario georreferenciado de proyectos. No se verificó un feed fiable de proyectos de planeamiento; por eso `proyectos.enabled: false`. Licencias y calendario también quedan desactivados. `geocode.jitter_missing` es `false`.

## Validación reproducible

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ultzama` — 2 pruebas correctas. Cubren una convocatoria no urbanística, metadatos de origen y paginación en ambos archivos.
- La captura local está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La cobertura declarada se limita a los dos archivos públicos municipales y al tablón activo de la sede. No incluye el BON general ni la plataforma general de contratación.
