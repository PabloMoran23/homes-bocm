# Santiago-Pontones — investigación municipal

## Fuentes oficiales

- Tablón municipal oficial, sede electrónica Gestiona: https://santiagopontones.sedelectronica.es/board/
- Inicio de la sede, enlaza al tablón: https://santiagopontones.sedelectronica.es/info.0
- Web del Ayuntamiento: https://www.santiagopontones.es/
- Página municipal de Urbanismo: https://www.santiagopontones.es/ayuntamiento/urbanismo/
- Transparencia de la sede: https://santiagopontones.sedelectronica.es/transparency
- Perfil del contratante municipal: https://santiagopontones.sedelectronica.es/contractor-profile
- Planeamiento de Diputación de Jaén (inventario provincial): https://www.dipujaen.es/conoce-diputacion/areas-organismos-empresas/areaF/urbanismo/planeamiento/

El tablón oficial es la fuente de captura para todas las materias. Se usa el lector compartido Gestiona y se pagina con «Mostrar más»; no se aplican filtros de materias, categorías ni fechas. La web municipal enlaza a esta misma sede. En el HTML público del tablón inspeccionado no aparecen enlaces ni menciones a archivo o histórico separado. La página de Urbanismo dice «No hay publicaciones de Urbanismo». El inventario de planeamiento de Diputación es provincial y no constituye una fuente municipal fiable de proyectos en curso. Por ello `proyectos.enabled` permanece `false`. Transparencia y el perfil del contratante son servicios distintos y no se capturan como réplicas del tablón.

El BOP de Jaén y el BOJA publican anuncios oficiales relacionados con el municipio, pero son boletines generales y no se incorporan a esta captura municipal. El perfil del contratante es un servicio de contratación separado y también queda fuera del alcance.

## Captura en vivo

Lectura realizada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.

- URL leída: https://santiagopontones.sedelectronica.es/board/
- Páginas: página inicial y una respuesta «Mostrar más» (1 clic).
- Anuncios: 17, sin truncamiento; lector compartido informó `truncated=false`.
- Categorías representadas incluyen anuncios, ayudas y subvenciones, entre otras; se conservaron los procedimientos y categorías originales cuando estaban publicados.
- Campos disponibles por fila: UUID estable de documento, título, URL oficial de vista previa, expediente, procedimiento, categoría, descripción y fecha de publicación. No todas las filas publican todos estos datos; el lector mantiene vacías las fechas no acreditadas.
- Fechas de publicación observadas: 2020-01-28 a 2026-12-04. No se encontró fecha de fin en las 17 filas de esta lectura.
- Categorías originales en esta captura: `Anuncios` (10) y `Ayudas y Subvenciones` (7).
- Hay avisos ajenos a urbanismo, incluidos la convocatoria y actas de un proceso selectivo y una resolución de subvenciones; se incluyen igual que el resto.
- Evidencia local de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Cobertura y límites

La captura cubre todas las filas públicas actualmente accesibles en el tablón oficial y el paginador terminó normalmente. No se localizó un archivo histórico específico dentro de la sede. La página municipal de Urbanismo no expone registros de planeamiento descargables ni un feed verificable, así que los proyectos se mantienen desactivados. No se incluye el BOP provincial general ni el servicio separado de contratación.
