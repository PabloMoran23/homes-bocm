# Xunqueira de Ambía — investigación de fuentes

## Tablón municipal

- Fuente principal: [Taboleiro de anuncios de la sede electrónica](https://xunqueiradeambia.sedelectronica.es/board/), plataforma Gestiona. La [web oficial municipal](https://www.xunqueiradeambia.org/sede-electronica/) identifica la sede electrónica como oficina virtual del Concello y enlaza a ella.
- El listado es transversal y se captura completo sin filtros por materia, categoría ni fecha. Gestiona publica una página inicial y carga páginas adicionales mediante «Mostrar más»; se usa `municipio.gestiona_board.read_board`, que mantiene la sesión y sigue esa paginación.
- La captura local solicitada se ejecutó mediante `municipio.anuncios_runner.update` el 2026-12-06, con `_output_dir=evidence/`: 29 anuncios en 2 páginas (1 petición «Mostrar más»), `truncated=false`, estado `complete=true`. Los archivos `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la evidencia. La captura incluye 28 registros en la categoría original «Ordenanzas e regulamentos» y uno en «Anuncios»; no se filtró ninguna materia. Incluye, por ejemplo, candidatos a jurado, medidas antifraude, ordenanzas y avisos municipales.
- Los 29 registros exponen título, expediente, procedimiento, categoría original, descripción, fecha de publicación, enlace de documento e ID estable Gestiona. La sede no expone fecha de fin en ninguno. Fechas de publicación observadas: 26 registros de 2011, 2 de 2024 y 1 de 2025.
- La sede solo expone el tablón vigente/de exposición; no se encontró un archivo histórico municipal independiente. El BOP de Ourense es una gazeta provincial general y queda fuera de esta captura. EidoLocal ofrece fichas municipales y enlaces a publicaciones del BOP, pero no es un espejo dedicado del tablón; se conserva como enlace útil: [ficha municipal EidoLocal](https://www.eidolocal.gal/es/guialocal/fichaguia?codigoEELL=32036).

## Planeamiento y otros flujos

- Se identificó referencia al PGOM municipal aprobado definitivamente en 2005, pero no un feed fiable, vigente y completo de proyectos/actuaciones urbanísticas. Por ello `proyectos.enabled: false`; la captura de anuncios sigue incluyendo anuncios de urbanismo si aparecen en el tablón.
- `licencias.enabled: false`: no se verificó un registro municipal de licencias concedidas.
- `schedule.enabled: false`; no se configuró geocodificación ni jitter.

## Alcance observado

- En la captura usada para validar el adaptador: 29 anuncios, 2 páginas visitadas, 0 fallos de página y sin truncamiento. Las fechas explícitas se normalizan a `YYYY-MM-DD`; no se completan fechas ausentes.
- La web municipal y la sede son accesibles públicamente. No se detectaron fuentes oficiales adicionales que sean un tablón municipal o un espejo dedicado de sus edictos. La contratación independiente y los boletines generales no se mezclan en la unión municipal.
