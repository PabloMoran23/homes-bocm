# Grañén (22116): fuentes municipales

## Tablón oficial

La web municipal [xn--gran-dpa1c.es](https://www.xn--gran-dpa1c.es/) enlaza su Sede Electrónica a [granen.sedipualba.es](https://granen.sedipualba.es/). La fuente de anuncios es el [tablón electrónico](https://granen.sedipualba.es/tablondeanuncios/). Se capturan sin filtros sus anuncios vigentes y el [archivo «Anuncios publicados»](https://granen.sedipualba.es/tablondeanuncios/default.aspx?pub=false), que ofrece un selector de páginas y de años. El [RSS oficial](https://granen.sedipualba.es/tablondeanuncios/tablon_rss.aspx) replica anuncios vigentes; se revisó como índice alternativo, pero el tablón y su archivo aportan la unión completa y los documentos asociados.

El archivo pagina mediante un postback ASP.NET; se recorrieron sus cinco páginas (30 resultados por página salvo la última). Se visitó también la lista vigente y el detalle público de cada registro. La unión deduplicada del tablero y el archivo produjo **139 anuncios**: **4 vigentes** y **135 archivados**. La captura en `evidence/anuncios.jsonl` registra `complete: true`, `truncated: false` y cuatro postbacks de paginación. Se visitaron **145 páginas HTTP** en total: 1 lista vigente, 5 páginas de archivo y 139 detalles. Los HTML originales están guardados en `evidence/granen/`.

La fecha de publicación/exposición está documentada para 139/139 anuncios: del **2023-11-29** al **2026-12-03**. La fecha fin de exposición también aparece para los 139: del **2023-12-01** al **2028-09-08**. Los 139 detalles muestran sello de tiempo; se encontraron **264 enlaces a adjuntos**. Se conservan títulos, códigos de anuncio, URL del detalle, fechas, sello y títulos/URL de adjuntos. El detalle público no expone campos de categoría original, procedimiento, expediente ni descripción; no se completan por inferencia. Las fechas se normalizan a ISO `YYYY-MM-DD`.

Se comprobó el host antiguo [granen.sedelectronica.es/info.0](https://granen.sedelectronica.es/info.0), que responde «La Sede Electrónica se encuentra temporalmente inactiva». El sitio municipal enlaza el servicio vigente de Sedipualba, donde el tablón y su archivo respondieron públicamente sin autenticación. No se halló un segundo tablón municipal oficial. Las noticias del sitio municipal no son otro registro oficial de anuncios. El BOP de Huesca y el BOA generales, así como la plataforma independiente de contratación, quedan fuera de esta captura; si un aviso de esos boletines se publica además en el tablón municipal, se incluye como aviso del tablón.

## Planeamiento y otros flujos

No se verificó un inventario municipal fiable de instrumentos o expedientes de planeamiento; la página de noticias no ofrece un feed de planeamiento. Por ello `proyectos.enabled` queda en `false`. `licencias.enabled` y `schedule.enabled` también quedan en `false`; `geocode.jitter_missing` es `false`.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_granen` pasa (2 pruebas: aviso de empleo no urbanístico y recorrido paginado). La captura local se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en el directorio de evidencia indicado; resultado: 139 filas, 4 postbacks, sin truncamiento.
