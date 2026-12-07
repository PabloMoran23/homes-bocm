# Montiel: investigación de anuncios y planeamiento

## Fuentes oficiales consultadas

- Tablón electrónico de la sede Gestiona: <https://ayuntamientodemontiel.sedelectronica.es/board/>. El sitio responde públicamente y muestra anuncios con título, procedimiento, categoría, descripción, expediente y fechas según el registro. Se lee con `municipio.gestiona_board.read_board`, incluida su paginación AJAX «Mostrar más».
- Archivo Municipal del portal oficial: <https://ayuntamientodemontiel.es/documentos.php>. Su página conjunta expone 276 documentos con fecha publicada, categoría/sección, título, descripción y enlace de PDF. Categorías observadas en los registros: Normativa y Ordenanzas (25), Convocatorias (79), Impresos y solicitudes (31), Archivo Municipal (112) y Actas de Plenos (29). Se capturan todos, también formularios, actas y documentos históricos, sin filtro temático.
- Listado oficial «Bandos y avisos municipales»: <https://ayuntamientodemontiel.es/bandos.php>, que identifica los comunicados del Ayuntamiento en Montiel Informa y enlaza cada aviso. La lectura verificada mostró 25 avisos, desde 31/07/2026 hasta 04/12/2026. La página no ofrece enlaces de paginación; la captura marca `truncated` por esta limitación visible.
- Enlace a Montiel Informa: <https://www.bandomovil.com/montiel>. Se usa como destino de los bandos, mientras que el índice municipal anterior es el listado que acredita su publicación oficial. No se halló un archivo histórico accesible por el índice municipal.
- La web oficial enlaza todavía la antigua página informativa del tablón, <https://ayuntamientodemontiel.es/ge-tablon_anuncios>, pero ahora devuelve 404. La sede Gestiona continúa accesible como tablón electrónico.

## Captura y cobertura observada

Captura en vivo realizada por `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. La salida tiene 325 registros y 325 IDs únicos: 24 de Gestiona, 276 del Archivo Municipal y 25 del índice de Bandos. En esta lectura no hubo duplicados entre fuentes. `origen_fuente` conserva la fuente concreta junto a `fuente=tablon_municipal` del runner. Las fechas solo se convierten a ISO si aparecen en la fuente.

La captura visitó 30 páginas: la inicial del tablón y sus 2 páginas AJAX; la página conjunta del archivo (276 artículos); el índice de Bandos y 25 páginas individuales enlazadas. Gestiona indicó el final de su listado. Cada llamada captura el tablón vigente, no el histórico de anuncios retirados. El estado exacto está en `evidence/anuncios_state.json` (2 clics, 325 filas, `complete: false`).

Metadatos observados: Gestiona, 24 fechas de publicación (09/10/2019–25/11/2026), categoría, procedimiento, expediente y descripción en los registros. Archivo Municipal, 181/276 fechas (31/03/2014–20/11/2026), 276 descripciones y 276 PDFs; las 95 fechas ausentes no se infieren. Bandos, 25/25 fechas (31/07/2026–04/12/2026), categoría y descripción en los detalles, 14 avisos con adjuntos.

La captura verifica título y adjunto en cada registro de archivo. Marca truncamiento si faltan filas o falla una fuente.

El índice de Bandos expuso 25 tarjetas pero no paginación, de modo que no se puede confirmar si hay avisos anteriores en el servicio vinculado. Se informa el recorte con `truncated: true`; no se consulta el BOP provincial general ni servicios de contratación ajenos a un tablón municipal.

## Planeamiento

El archivo oficial contiene anuncios de información pública del Plan de Ordenación Municipal de 2015 y 2017, pero no hay una página o feed vigente que permita seguir expedientes de planeamiento/proyectos. Por ello `proyectos.enabled: false`. Los documentos históricos permanecen en la captura general de anuncios/documentos y no se presentan como una fuente actual de proyectos.

Licencias y agenda se mantienen desactivadas; no se encontró un registro público fiable para licencias. No se infieren coordenadas.
