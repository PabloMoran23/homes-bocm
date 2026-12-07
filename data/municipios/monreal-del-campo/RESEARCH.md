# Investigación: Monreal del Campo

## Anuncios oficiales

- Fuente principal: [Tablón de anuncios de la sede electrónica municipal](https://monrealdelcampo.sedelectronica.es/board/), sede oficial esPublico Gestiona. Se configura `anuncios.enabled: true` y se usa el lector compartido `municipio.gestiona_board`; no se filtra por categoría, procedimiento, tema ni fecha.
- La sede enlaza el tablón desde su [página de inicio](https://monrealdelcampo.sedelectronica.es/info.0). La navegación también expone trámites, perfil de contratante y transparencia; no son listados ni archivos dedicados de avisos municipales, por lo que no se incorporan como fuentes de anuncios. El perfil de contratante es un servicio de contratación separado.
- El tablón verificado presenta avisos en exposición y botón «Mostrar más». No ofrece un enlace de archivo histórico en la página revisada. No se halló réplica oficial dedicada del tablón en otra administración.
- El [Boletín Oficial de la Provincia de Teruel](https://bop.dpteruel.es/) publica números y anuncios de muchos municipios. Su archivo es provincial general, no un archivo dedicado a Monreal del Campo, por lo que queda fuera de esta captura. Los enlaces a documentos del BOP incluidos en el tablón municipal sí se capturan como avisos municipales.
- Los documentos individuales se enlazan mediante URL oficial estable `https://monrealdelcampo.sedelectronica.es/preview-document/<UUID>`.

## Captura de verificación

- Ejecución: `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`, el 2026-12-06.
- URL base y página inicial visitada: `https://monrealdelcampo.sedelectronica.es/board/`.
- Paginación: 1 página inicial y 1 solicitud AJAX de «Mostrar más»; 1 clic, 12 filas únicas, `truncated=false`, estado `complete=true`. El lector llegó al final anunciado por el sitio.
- Evidencia conservada en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/board-first-page.html`.
- Se capturaron 12 avisos. Todos conservan el UUID/documento, título, URL de documento, expediente, descripción, categoría original (`Anuncios`) y procedimiento cuando la fuente los publica. El tablón no publicó fecha de fin en los registros revisados. Las fechas de publicación visibles abarcan del 2026-10-06 al 2026-12-03; fueron normalizadas a ISO. Categorías de procedimiento encontradas: Fomento de la Actividad Económica, Modificaciones Presupuestarias, Nombramientos, Padrón Fiscal, Planificación y Ordenación de Personal, y Selecciones de Personal y Provisiones de Puestos.
- La muestra incluye avisos de empleo, fiscalidad, modificaciones presupuestarias y personal. El universo de captura se define por todas las filas visibles, no por esos ejemplos temáticos.
- La primera conexión directa necesitó `insecure_ssl: true` porque la cadena TLS de la sede no se valida con el almacén local de certificados. La lectura pública respondió HTTP 200; no hubo bloqueo de acceso ni fallo de páginas.

## Planeamiento y otros flujos

- La ficha de [geodatos de ICEARAGON para Monreal del Campo](https://icearagon.aragon.es/fichaDescarga/fichaDescarga_44153.html) incluye una capa de planeamiento urbanístico con fecha de conjunto 2022 y escala 1:15.000. Es un recurso oficial útil para cartografía/consulta de planeamiento, pero no es un feed de expedientes municipales en curso ni un registro incremental verificable de proyectos o modificaciones. No se habilita `proyectos` para evitar tratar una capa estática como flujo de anuncios/proyectos; las publicaciones relacionadas que estén vigentes sí entran por el tablón.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias municipales concedidas.
- `schedule.enabled: false`: no se verificó una fuente municipal apta para un calendario de ejecución.
- Se deja `geocode.jitter_missing: false`; no se inventan coordenadas.
