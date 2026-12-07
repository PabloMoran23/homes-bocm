# Tamarite de Litera

## Anuncios oficiales

- Fuente capturada: tablón oficial de la sede electrónica Gestiona, [https://tamaritedelitera.sedelectronica.es/board/](https://tamaritedelitera.sedelectronica.es/board/). La sede enlaza el tablón desde su [página de información](https://tamaritedelitera.sedelectronica.es/info.0).
- Se utiliza `municipio.gestiona_board.read_board`; la captura inspecciona el listado de anuncios vigentes y sigue los controles «Mostrar más» de Wicket hasta el final. No se encontró un archivo histórico público separado en la sede.
- La captura en `evidence/anuncios.jsonl` devolvió **9 anuncios en 1 página** (0 clics, `truncated=false`; estado completo). La lectura se hizo el 2026-12-05 UTC. Las fechas de publicación visibles abarcan 2023-03-22 a 2026-12-02; la sede no dio fecha fin en ninguno de los nueve registros.
- Los metadatos expuestos incluyen identificador UUID del documento, enlace de vista previa, título, expediente, procedimiento, categoría, descripción y fecha de publicación. Hay registros de empleo público, padrón, y anuncios de carácter fiscal/normativo y de actividad; no se aplican filtros temáticos.
- La sede publica exclusivamente los registros vigentes en este tablón. El listado fue accesible y no indicó truncamiento. No se ha incorporado el BOP de Huesca general ni el servicio de contratación general, que son feeds separados del tablón municipal.
- El test de regresión simula una página adicional y verifica que se captura también un bando no urbanístico junto con un anuncio de empleo.

## Planeamiento y proyectos

No se verificó un inventario municipal fiable y consultable de proyectos o planeamiento; por ello `proyectos.enabled` está desactivado. La cobertura de anuncios generales del tablón sigue activa. `licencias`, `schedule` y la aleatorización de geocodificación están desactivados según el alcance de esta integración.
