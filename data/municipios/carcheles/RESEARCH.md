# Cárcheles: fuentes y captura municipal

## Fuentes oficiales consultadas

- Tablón oficial de la sede electrónica (Gestiona): <https://carcheles.sedelectronica.es/board/>. Consultado el 2026-12-06. La captura pública respondió correctamente y el tablón cargó anuncios con el listado inicial y una carga adicional mediante el botón de paginación.
- Portal municipal, enlace «Tablón de Edictos»: <https://www.carcheles.es/>. Su enlace lleva al mismo tablón de la sede, por lo que no es un segundo listado.
- Página municipal de Urbanismo: <https://www.carcheles.es/ayuntamiento/urbanismo/>. Consulta pública sin feed de publicaciones, inventario de planeamiento ni archivo fiable de proyectos verificable. Por ello `proyectos.enabled: false`; los anuncios urbanísticos que aparezcan en el tablón general se capturan sin filtro.
- El BOP de Jaén y el BOJA publican actos municipales en sus ediciones generales, pero no son un espejo dedicado exclusivamente al tablón municipal. Quedan fuera de esta captura por alcance. Un ejemplo oficial de publicación urbanística BOJA está en <https://www.juntadeandalucia.es/boja/2026/6/32>.

## Método y cobertura del tablón

El manifest fija `anuncios.enabled: true`, la URL oficial del tablón y el adaptador municipal; este último delega la lectura a `municipio.gestiona_board.read_board`. La lectura no filtra por tema, categoría ni fecha. El portal público ofrece un único listado de anuncios vigentes y el botón «Mostrar más» de Gestiona; el lector mantiene la sesión y sigue esa paginación. No se halló un archivo histórico público adicional del tablón.

Captura en vivo ejecutada con `municipio.anuncios_runner.update` el 2026-12-06 (UTC): estado `ok`, **16 avisos**, **1 clic de paginación**, `truncated: false` / `complete: true`. Se visitó la portada `https://carcheles.sedelectronica.es/board/` y la página adicional indicada por la respuesta AJAX de Gestiona. Los documentos se enlazan mediante sus URL oficiales `https://carcheles.sedelectronica.es/preview-document/<UUID>`.

La sede proporcionó fechas de publicación para los 16 registros, desde 2025-01-02 hasta 2026-12-02; no proporcionó fecha de fin para ninguno. Conservamos categorías y procedimientos originales: 9 con categoría «Anuncios», 6 «Órganos de gobierno» y 1 «Ayudas y Subvenciones». Los campos de expediente están disponibles en los registros. Se incluyen avisos de selección de personal, notificaciones, subvenciones, actas, padrón electoral y demás tipos publicados, sin clasificación temática durante la captura. Adjuntos o detalles adicionales se conservan cuando están expuestos por el tablón.

Evidencia local de la lectura solicitada:

- `evidence/anuncios.jsonl` — los 16 registros completos capturados.
- `evidence/anuncios_state.json` — URL, fecha de captura, número de cargas y estado completo.

No se observó una brecha de lectura en la captura realizada. La cobertura se limita a avisos actualmente expuestos por el tablón; no se atribuye al listado actual la cobertura de publicaciones retiradas de la sede.
