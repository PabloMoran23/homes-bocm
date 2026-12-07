# La Carolina: fuentes municipales

## Anuncios oficiales

- Tablón municipal oficial (Gestiona): <https://lacarolina.sedelectronica.es/board/>.
- La página municipal de inicio enlaza «Tablón de Edictos» a ese mismo tablón: <https://www.lacarolina.es/>.
- La sede muestra «Mostrando: Todos», los campos Documento, Expediente, Procedimiento, Categoría, Descripción y Fecha de Publicación, y ofrece «Mostrar más» con paginación Wicket. Se usa el lector común `municipio.gestiona_board`; no se aplican filtros de materias, categorías ni fechas.
- Se revisó el portal de transparencia (<https://lacarolina.sedelectronica.es/transparency>). Sus secciones de contratación y urbanismo contienen documentos clasificados y el portal enlaza al tablón, pero no se identificó allí un tablón municipal paralelo ni un archivo del tablón. El enlace «Perfil de contratante» lleva a la Plataforma de Contratación del Sector Público, que es un servicio separado y queda fuera de esta captura.
- No se encontró una gaceta municipal ni un archivo público independiente de anuncios. El BOP de Jaén (<https://bop.dipujaen.es/>) es el boletín provincial general, no una edición municipal dedicada. La página de la sede enlaza al BOP, pero no se incorpora como feed municipal. Tampoco se encontró una réplica dedicada del tablón alojada por la Diputación.

## Captura en vivo

Ejecutada el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` fijado en `evidence/`.

- URL leída: <https://lacarolina.sedelectronica.es/board/>.
- Resultado: 17 anuncios; 1 clic Wicket en «Mostrar más» (2 páginas visitadas); `truncated=false`, `complete=true`.
- Los 17 avisos conservan ID Gestiona estable basado en host e identificador UUID del documento, enlace oficial de previsualización, título/documento, expediente, procedimiento, categoría, descripción y fecha cuando la fuente la publica. No se asignaron fechas ausentes.
- Categorías publicadas: Anuncios (4), Ayudas y Subvenciones (4), Urbanismo (3), Ordenanzas y reglamentos (3), Empleo Público (2) y Órganos de gobierno (1).
- Fechas explícitas de publicación: 2025-01-07 a 2026-12-04. La distribución incluye 4 avisos del 2026-12-04; 1 del 2026-12-03; 2 del 2026-12-01; 1 del 2026-11-10; 2 del 2026-11-09; 3 del 2026-11-06; 1 del 2026-10-27; 1 del 2026-10-22; 1 del 2026-10-21; y 1 del 2025-01-07.
- Los resultados se guardaron en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Todos quedan pendientes de clasificación por el pipeline.
- Cobertura: lectura completa del listado que la sede expone actualmente. No se observó una función de archivo histórico separada; por tanto, el resultado no afirma cubrir avisos retirados que ya no exponga el tablón. No se omiten feeds provinciales generales ni el servicio independiente de contratación porque no son tablones municipales ni espejos dedicados.

## Planeamiento y proyectos

- La sede incorpora avisos urbanísticos en el tablón común (por ejemplo, documentación de evaluación ambiental y actuaciones de planeamiento), y esos avisos sí se capturan en anuncios.
- El Portal de Información Ambiental de la Junta publica resoluciones ambientales de instrumentos concretos, entre ellas actuaciones de La Carolina: <https://www.juntadeandalucia.es/medioambiente/daepu/>. Es una fuente sectorial de resoluciones ambientales y no un inventario municipal completo y vigente de proyectos de planeamiento.
- El Ayuntamiento informó que había iniciado la preparación del PGOM dentro de la Agenda Urbana, pero no ofrece en esa página un inventario de proyectos publicables con registros estables: <https://www.lacarolina.es/blog/2024/11/08/dia-mundial-del-urbanismo-recorrido-de-la-agenda-urbana/>.
- No se verificó un feed fiable, completo y mantenido de proyectos urbanísticos. `proyectos.enabled=false`; la cobertura disponible de anuncios urbanísticos está en la captura general del tablón. `licencias.enabled=false` por ausencia de un registro público y fiable verificado.

## Verificación

- `python -m unittest municipio.test_la_carolina`: 2 tests OK. Los tests comprueban que se conserva un anuncio no urbanístico con categoría/fecha/expediente y que el lector recorre dos páginas, deduplica por IDs Gestiona y devuelve las filas de ambas.
