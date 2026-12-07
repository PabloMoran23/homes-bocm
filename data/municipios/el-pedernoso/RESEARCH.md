# El Pedernoso: anuncios, planeamiento y cobertura

## Tablón oficial

- Fuente principal: [tablón de anuncios de la sede electrónica](https://elpedernoso.sedelectronica.es/board/), servido por esPublico Gestiona. La [portada de la sede](https://elpedernoso.sedelectronica.es/info.0) enlaza el mismo tablón y enseña una selección de publicaciones.
- Se utiliza el lector compartido `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y `anuncios.board_url` a la URL oficial.
- El tablón observado tiene formulario de búsqueda textual y botón «Mostrar más». No ofrece enlace o control visible para un archivo separado de anuncios caducados. El lector hizo la petición inicial y dos llamadas Wicket de continuación, visitando 3 respuestas del tablón en total; no repitió páginas ni observó errores o límite de lectura.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: 29 anuncios, `complete: true`, `truncated: false`. Se mantuvieron todas las categorías observadas: 24 «Ordenanzas y reglamentos», 4 «Anuncios» y 1 «Órganos de gobierno». Cada fila conserva título, expediente, procedimiento, categoría, descripción, URL de previsualización e identificador del documento. Los 29 registros incluyen fecha explícita de publicación; fechas observadas: 2014-12-01, 2025-08-25, 2026-11-25 y 2026-12-03. Las fechas antiguas corresponden a ordenanzas que siguen expuestas en el tablón actual, no se han inferido.
- La captura incluye publicaciones no urbanísticas (entre ellas documentación de escuela infantil, ordenanzas y convocatoria plenaria); no se aplican filtros de tema, categoría o fecha.

## Otros espacios municipales consultados

- La web municipal [Documentos](https://www.elpedernoso.eu/documents/) ofrece un repositorio de documentos —incluidas ordenanzas y algunos documentos publicados en el BOP—, no un listado identificado como tablón ni un archivo de exposiciones; por ello no se añade como otro feed de anuncios. El sitio responde, pero su certificado TLS estaba caducado al consultarlo; fue posible inspeccionarlo mediante una conexión de lectura con verificación TLS desactivada. Sirve como enlace municipal útil para consultar documentos.
- [El Pedernoso Informa en Bandomóvil](https://www.bandomovil.com/elpedernoso) expone publicaciones y archivo de comunicaciones municipales. Es un canal informativo general, no una réplica identificada del tablón jurídico de Gestiona; no se mezcla con los avisos oficiales para evitar atribuir publicaciones de comunicación como anuncios de exposición.
- No se encontró una réplica del tablón de El Pedernoso alojada en Diputación. El [BOP de Cuenca](https://sede.dipucuenca.es/) es el boletín provincial general, no una edición municipal dedicada, por lo que queda fuera de esta captura. El perfil independiente de contratación también queda fuera del ámbito solicitado.

## Planeamiento y licencias

- `proyectos.enabled: false`: no se verificó un feed municipal fiable de proyectos de planeamiento ni un inventario municipal de actuaciones urbanísticas. La documentación autonómica localizada indica que El Pedernoso carece de planeamiento municipal propio y se rige por las Normas Subsidiarias Provinciales. El [registro autonómico de planeamiento municipal](https://urbanismo.castillalamancha.es/planeamiento-municipal-cloned) y la [base de datos de planeamiento general municipal del MIVAU](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_Castilla-La-Mancha.pdf) son enlaces de referencia, no un feed de expedientes municipales.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias municipales.
- `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación reproducible

- `python -m unittest municipio.test_el_pedernoso`: 1 test pasó. La prueba utiliza dos páginas simuladas e incluye un anuncio de urbanismo y otro de empleo, ambos preservados por el lector, con categorías, fechas e IDs estables.
- Captura en vivo: `anuncios_runner.update` devolvió `status: ok`, 29 filas, 2 llamadas de continuación y `truncated: false`.
