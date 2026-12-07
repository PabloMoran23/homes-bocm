# Navarrés — fuentes y cobertura

## Fuentes oficiales consultadas

- **Tablón electrónico municipal (esPublico Gestiona):** <https://navarres.sedelectronica.es/board/>. Fuente primaria y configurada en `anuncios.board_url`. La portada oficial de la sede, <https://navarres.sedelectronica.es/info.0>, enlaza el tablón y muestra avisos recientes; el portal incluye también el enlace «Tablón de anuncios ampliado», que conduce a la misma interfaz pública del tablón. El HTML del tablón entregó siete filas y no ofreció control «Mostrar más» en esta lectura; por ello el lector compartido informó `clicks=0`, `truncated=false` y la captura es completa para el listado servido.
- **Ayuntamiento:** <https://www.navarres.es/>. Se revisó su navegación y su sección de noticias (<https://www.navarres.es/noticias>); no se identificó un segundo tablón o boletín oficial municipal ni un archivo oficial de edictos independiente. La sede enlaza además la plataforma general de contratación, que es un servicio externo y no parte de esta captura.
- **Archivo:** no se encontró una vista de archivo histórico por fecha en el tablón oficial revisado. La interfaz Gestiona expone los anuncios que devuelve el tablón actual, no una colección histórica documentada. No se infiere que el listado actual cubra avisos ya retirados.

## Captura viva

Ejecutada con `municipio.anuncios_runner.update` y `manifest._output_dir=Path('evidence')` el 2026-12-06. Resultado: `status=ok`, 7 avisos, 0 clics de paginación, `truncated=false`; los registros se conservaron como `clase: pendiente`. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Todos los siete registros documentan `fecha_publicacion`: cuatro con `2026-12-01`, uno con `2026-11-03` y dos con `2026-10-29`. Ninguno aporta `fecha_fin`. El tablón expone título, expediente en los siete casos, procedimiento en seis, categoría en los siete, descripción en los siete y URL pública del documento/preview en los siete. La página preview consultada devuelve el PDF oficial en un `iframe` de vista previa; no hay un enlace de descarga estable independiente visible en las filas del tablón. La fecha corresponde al dato visible del tablón; no se agregaron fechas inferidas. La captura incluye empleo (bolsa de educadora), enajenación patrimonial, avisos clasificados como urbanismo y ordenanzas; no se filtró por tema.

## Alcance y límites

La captura es del tablón oficial municipal y sus documentos enlazados, sin incluir el BOP de Valencia general ni la plataforma independiente de contratación. Son referencias oficiales útiles para consultas externas: <https://bop.dival.es/> y <https://contrataciondelestado.es/>; el BOP no se incorpora como feed porque no es un espejo dedicado exclusivamente al municipio.

No se verificó un feed municipal estable de planeamiento con inventario de instrumentos y publicaciones: la sede ofrece trámites de urbanismo, pero un trámite o formulario no acredita un inventario de planes. Por eso `proyectos.enabled=false`. `licencias.enabled=false` porque tampoco se verificó un registro público de licencias concedidas. `schedule.enabled=false`; la sede no publica calendario de sesiones como fuente de avisos capturable en el alcance pedido. El tablón sí captura avisos urbanísticos cuando se publican allí.

No se constató una denegación de acceso en la consulta realizada. El archivo histórico, si se conserva en algún servicio no enlazado desde la sede, no pudo verificarse públicamente y constituye un límite de cobertura.
