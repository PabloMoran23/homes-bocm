# Investigación municipal: Lanaja

## Fuentes de anuncios

La sede electrónica del Ayuntamiento identifica el tablón público en
[https://lanaja.sedipualba.es/tablondeanuncios/](https://lanaja.sedipualba.es/tablondeanuncios/).
La página de anuncios publicados enlaza expresamente una suscripción RSS en
[https://lanaja.sedipualba.es/tablondeanuncios/tablon_rss.aspx](https://lanaja.sedipualba.es/tablondeanuncios/tablon_rss.aspx)
y permite consultar las fichas y documentos de cada aviso. La lista vigente es
[default.aspx](https://lanaja.sedipualba.es/tablondeanuncios/default.aspx). La consulta pública
[default.aspx?pub=false](https://lanaja.sedipualba.es/tablondeanuncios/default.aspx?pub=false)
ofrece el archivo con selector de página ASP.NET. El
capturador envía el postback del selector con la cookie de sesión y lee todas las
páginas disponibles; no filtra por tema, fecha ni área.

El Ayuntamiento mantiene también la sección oficial [Tablón de anuncios](https://www.lanaja.es/tabl%C3%B3n-de-anuncios),
con tarjetas públicas que no forman parte del RSS de la sede. Se captura su lista
visible y se deduplica por el ID Liferay, manteniéndola como fuente separada.

El perfil de contratante de la web enlaza a la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/).
Es un servicio de contratación independiente, no un tablón municipal o un archivo
dedicado de avisos, por lo que se deja como enlace útil y fuera del conjunto. El
[BOP de Huesca](https://bop.dphuesca.es/) es un boletín provincial general; sus
publicaciones municipales que el Ayuntamiento incorpora al tablón ya están
capturadas desde la sede. No se captura el BOP completo ni se marca incompleto por
no incluir publicaciones provinciales ajenas al tablero de Lanaja.

## Captura verificada

Captura en vivo realizada con `municipio.anuncios_runner.update` el 2026-12-06,
con `manifest._output_dir` apuntando a `evidence/`:

- 2 páginas del archivo Sedipualba consultadas (una navegación de página); 53
  fichas obtenidas de esas páginas.
- Lista vigente consultada: 8 anuncios. RSS oficial consultado: 8 registros, con
  los mismos 8 IDs que la lista vigente; los 8 IDs son adicionales al archivo.
- Se consultaron las 61 fichas Sedipualba deduplicadas y sus adjuntos públicos.
- 1 página del tablón del sitio municipal consultada: 3 tarjetas.
- Total deduplicado: 64 avisos, 61 de la sede y 3 del sitio municipal. El estado
  del runner fue `ok`, `complete: true`, `truncated: false`.
- Fechas de publicación documentadas: 64/64, entre 2024-11-29 y 2026-11-24.
  Fecha final de exposición documentada en 61/64.
- La sede muestra como área de todos los avisos capturados «Secretaría» (61/61).
  Las fichas proporcionan código de anuncio y al menos un enlace de documento en
  los 61 casos de sede. No se expone procedimiento ni descripción textual en esas
  fichas. Dos de las tres tarjetas de la web muestran categoría Ayuntamiento y
  las tres tienen resumen.
- Se visitaron las dos páginas del archivo, la lista vigente, el RSS, las 61 fichas
  y la página municipal (66 páginas en total). El capturador conserva sus HTML/XML,
  además de `anuncios.jsonl` y `anuncios_state.json`, en el directorio de evidencia
  del lote.

No se encontró un registro municipal público y fiable de expedientes de
planeamiento o proyectos: el portal solo ofrece trámites para solicitar
autorizaciones urbanísticas y no un inventario de actuaciones. La contratación
está en una plataforma separada. Por eso `proyectos.enabled: false`; no se
reporta cobertura de proyectos. `licencias.enabled` y `schedule.enabled` también
son `false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_lanaja`
ejecutó correctamente dos pruebas: aviso no urbanístico, fechas y URL del origen;
y postback de paginación con registros en dos páginas.
