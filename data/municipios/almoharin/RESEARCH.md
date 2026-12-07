# Almoharín: fuentes y captura

## Fuentes oficiales comprobadas

- [Tablón municipal](https://www.almoharin.es/tablon-de-anuncios/): página Liferay del Ayuntamiento con entradas y archivo público. El lector recorre las páginas del portlet y abre cada ficha para conservar sus enlaces oficiales.
- [Tablón de la sede electrónica](https://almoharin.sedelectronica.es/board/): sede esPublico Gestiona. La lectura pública en vivo devolvió la tabla vacía con su mensaje de “No se han encontrado elementos”; se conserva como fuente consultada. El adaptador usa el lector compartido `municipio.gestiona_board.read_board`.
- Las fichas del tablón enlazan, cuando corresponde, al documento del [BOP de Cáceres](https://bop.dip-caceres.es/bop/). Se guardan esos enlaces como adjuntos de los anuncios publicados en el tablón. No se captura el BOP general como una fuente municipal adicional: publica avisos de muchas entidades y no es un tablón ni un archivo dedicado a Almoharín.
- [Almoharín Informa en Bandomóvil](https://www.bandomovil.com/almoharin) es un canal de comunicaciones municipales útil, pero no se verificó como tablón oficial de edictos ni como archivo de publicaciones; por eso no se mezcla con la captura del tablón.

No se localizó otro tablón o archivo oficial municipal distinto de la página web y la sede electrónica indicadas. En particular, los enlaces BOP se conservan desde las fichas del espejo municipal sin convertir la búsqueda general del boletín en una fuente de captura adicional.

## Captura en vivo

Ejecución el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`.

- Resultado: `status=ok`, 335 avisos únicos, `truncated=false`, estado completo.
- CMS: cinco páginas de portlet consultadas (índices 1–5); las páginas 1–4 expusieron registros y la 5 confirmó el final del archivo. También se consultaron las 335 fichas enlazadas; ninguna falló. Las páginas de archivo se solapan y se deduplican por el ID estable de contenido Liferay.
- Sede Gestiona: una página pública consultada; tablón vacío confirmado, cero avisos y cero clics de paginación.
- Fechas de publicación expresas: 335/335, entre `2012-03-30` y `2026-12-01`.
- Expediente/CVE BOP extraído del título cuando estaba escrito: 252/335.
- Fichas con enlaces oficiales: 320/335; 322 enlaces en total, principalmente al documento del BOP de Cáceres. No se encontraron categoría, procedimiento ni fechas de fin como campos publicados en las fichas; esos valores se dejan vacíos.
- Los anuncios quedan con `clase: pendiente` por el pipeline común.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La captura cubre los avisos presentes en el tablón municipal y sus páginas de archivo accesibles en esta lectura. No hubo fallos ni límites alcanzados. Los feeds generales del BOP y de contratación no se consideran omisiones del tablón municipal; las fichas capturadas mantienen sus enlaces cuando los publican.

## Planeamiento y otras salidas

No hay un feed oficial municipal verificable de instrumentos de planeamiento o proyectos. El portal ofrece publicaciones puntuales, pero no un inventario fiable con el que construir esa salida, por lo que `proyectos.enabled=false`. `licencias.enabled=false` y `schedule.enabled=false`; la geocodificación faltante no recibe jitter.
