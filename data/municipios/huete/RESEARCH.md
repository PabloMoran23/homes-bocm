# Huete: investigación de anuncios y planeamiento

## Anuncios

- Fuente primaria capturada: [Tablón de anuncios de la sede electrónica](https://huete.sedelectronica.es/board/), Gestiona. La página respondió HTTP 200 y fue leída con `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y la URL oficial.
- Captura local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. El 2026-12-06 devolvió 3 avisos, 0 clics de paginación y `complete: true`. Los tres documentos, expedientes y datos publicados son:
  - “Anuncio de la convocatoria”, PLN/2026/12, “Convocatoria de El Pleno”, categoría “Anuncios”, fecha de publicación 2026-12-05; descripción: convocatoria de sesión plenaria 10/12/26.
  - “Anuncio de Información Pública”, 459/2025, “Procedimiento Genérico”, categoría “Anuncios”, 2026-12-04; expediente de desafectación de parcela sobrante de vía pública en Castillejo del Romeral.
  - “Anuncio de Aprobación Inicial”, 1033/2026, “Operaciones de Crédito y Financiación”, categoría “Anuncios”, 2026-12-03; aprobación inicial de crédito extraordinario.
- La sede enlaza los detalles como `https://huete.sedelectronica.es/preview-document/{UUID}`. Se conserva el identificador de documento y un ID estable basado en host más documento. La fuente no mostró fechas finales ni adjuntos en las filas capturadas.
- La web municipal expone además el archivo histórico [categoría Tablón de anuncios](https://www.huete.org/wp/category/tablon/) (paginado; en la consulta observada indicaba 202 páginas) y un [archivo antiguo de anuncios finalizados](https://www.huete.org/web/municipal/?p=anuncios1). Son páginas municipales oficiales distintas del tablón electrónico vigente y no se mezclan con el BOP provincial. Esta captura registra el tablón vigente de la sede; esos archivos históricos quedan fuera de la extracción actual.
- El [BOP de Cuenca](https://www.dipucuenca.es/bop) y el perfil/plataforma de contratación provincial son publicaciones generales o servicios independientes, por lo que no se incorporan al conjunto municipal. Las convocatorias municipales que se publican en el BOP pueden citarse desde el anuncio municipal.

## Planeamiento

- Se localizaron las páginas municipales [Urbanismo](https://www.huete.org/wp/urbanismo/) y [Normas Subsidiarias de Planeamiento](https://www.huete.org/wp/normas-subsidiarias-de-planeamiento/). Presentan información/documentación estática, no un registro fiable y paginado de publicaciones de expedientes de planeamiento. Por eso `proyectos.enabled: false`; no se infieren proyectos ni fechas desde el catálogo estático.
- `licencias.enabled: false`: no se verificó un registro público de licencias concedidas. `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Validación

- Prueba determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_huete` (1 test OK). Comprueba una convocatoria de empleo sin filtrar y lectura de una segunda página del lector Gestiona.
- Captura en vivo ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`; estado `ok`, 3 registros y tablón completo según el lector.
