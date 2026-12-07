# Berango: fuentes y captura

## Fuentes oficiales comprobadas

- Tablón oficial de la sede electrónica (Gestiona): <https://berango.egoitzaelektronikoa.eus/board/>. Es el tablón general municipal y expone anuncios de distintas materias. El detalle de cada fila enlaza al documento mediante `/preview-document/<UUID>`.
- Sección municipal «Anuncios»: <https://www.berango.eus/anuncios?lang=es>. Está publicada como feed de actualidad/anuncios y muestra entradas municipales adicionales, por lo que se considera una fuente relevante para la unión. La lectura directa desde este entorno devolvió HTTP 403; se comprobó el resultado mediante la página oficial indexada y se intentó de nuevo sin acceso anónimo. No se usaron copias no oficiales. Por ello el lector conserva el tablón Gestiona y marca la captura como parcial (`truncated=true`).
- El Boletín Oficial de Bizkaia es la gazeta provincial general; queda fuera del alcance como fuente general. El tablón de la sede es la réplica municipal oficial verificable para avisos que remiten al BOB.
- Transparencia municipal enlaza a la sede electrónica: <https://www.berango.eus/transparencia?lang=es>. No se encontró un archivo/tablón municipal adicional distinto al tablón de sede.

## Captura de anuncios

Lectura local ejecutada el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `_output_dir=evidence/`.

- Tablón consultado: `https://berango.egoitzaelektronikoa.eus/board/`.
- Páginas: primera página más una petición Wicket «Mostrar más» (1 clic); el lector encontró 33 filas únicas. El paginador quedó agotado (`truncated=false` en el resultado del lector Gestiona).
- La fuente adicional `https://www.berango.eus/anuncios?lang=es` fue inaccesible por HTTP 403. La unión general queda así incompleta (`truncated=true`, `complete=false`) aunque el tablón Gestiona sí se recorrió por completo.
- Captura combinada guardada en `evidence/anuncios.jsonl`: 33 avisos, todos `clase: pendiente` para clasificación posterior. Fechas de publicación proporcionadas por la sede: 16 fechas distintas, del 2026-01-26 al 2026-11-26. No se observaron fechas de fin. Los campos disponibles incluyen UUID de documento, título, URL de vista previa, expediente cuando consta, procedimiento, categoría original, descripción y fecha de publicación.
- Categorías originales: Hirigintza (15), Enplegu Publikoa (7), Gobernu-organoak (5), Iragarkiak (4), Ordenantzak eta Araudiak (2). Se conservaron también procedimientos y materias no urbanísticas; no se aplicó ningún filtro.
- Estado (`evidence/anuncios_state.json`): 33 filas, `complete=false` por la sección municipal adicional denegada.

## Planeamiento y otros flujos

El tablón contiene avisos de urbanismo y planeamiento, pero no es un inventario estructurado de proyectos o una fuente verificable de geometría/estado. No se encontró un feed municipal específico de planeamiento; `proyectos.enabled=false`. `licencias.enabled=false` porque tampoco se verificó un registro público fiable de licencias concedidas. `schedule.enabled=false`; la ubicación faltante no se aleatoriza (`geocode.jitter_missing=false`).
