# Alcorisa: fuentes y captura

## Anuncios oficiales

- Tablón municipal vigente: [https://alcorisa.sedelectronica.es/board/](https://alcorisa.sedelectronica.es/board/), servido por la sede electrónica oficial Gestiona. Se usa `municipio.gestiona_board.read_board`, que conserva cada anuncio y sigue las peticiones AJAX de «Mostrar más» hasta el final o hasta sus límites de seguridad. La ficha de la sede enlaza al mismo tablón en [https://alcorisa.sedelectronica.es/](https://alcorisa.sedelectronica.es/).
- Revisión en vivo realizada el 2026-12-06. Resultado: 9 avisos, 0 clics de paginación, `truncated=false` y `complete=true`; no hubo páginas fallidas. El listado observado tenía nueve filas y no ofrecía «Mostrar más» ni una página de archivo. No se encontró un archivo público separado del tablón en la sede.
- La captura está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Cada fila incluye ID Gestiona estable, URL absoluta de previsualización, título, fecha de publicación documentada, expediente, categoría, procedimiento y descripción cuando estaban disponibles. Las nueve filas traían fecha de publicación: `2026-12-04` (1), `2026-12-02` (7) y `2025-01-15` (1). Ninguna fila expuso fecha de fin ni adjuntos aparte de la propia previsualización del documento. Los originales publicados se conservan: categorías «Empleo Público» y «Anuncios», y los procedimientos originales incluyen subvenciones a otra administración, bajas del padrón, elecciones y recursos administrativos. No se filtraron avisos por materia.
- No se capturan el BOP de Teruel general ni el servicio independiente de contratación del Estado: son fuentes generales, no espejos dedicados del tablón municipal. La sede enlaza al perfil de contratante estatal en [https://contrataciondelestado.es/](https://contrataciondelestado.es/). La presencia de avisos con título «Anuncio BOE publicado» no convierte el BOE en un espejo del tablón.

## Planeamiento y proyectos

- Fuente autonómica oficial de información territorial por municipio: [ICEARAGON, ficha de Alcorisa](https://icearagon.aragon.es/fichaDescarga/fichaDescarga_44014.html). Publica el conjunto «Planeamiento Urbanístico del Municipio de Alcorisa: Clasificación de suelo, Uso global», con fecha de datos 2022 y escala 1:15.000. Es cartografía temática y no contiene geometría individual de expedientes.
- Archivo oficial de expedientes de planeamiento: [Sistema de Información Urbanística de Aragón (SIUa)](https://idearagon.aragon.es/archivoSIUa/). El [acuerdo oficial de aprobación del PGOU](https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VEROBJ&MLKOB=86478980404&type=pdf) acredita aprobación definitiva el 2005-07-28. El registro regular de proyectos conserva el PGOU como referencia municipal; la cobertura de expedientes nuevos/modificaciones no equivale a una descarga completa del archivo SIUa.
- Una ficha de expediente SIUa consultada confirma que en 2017 el PGOU era el instrumento general vigente y enumera modificaciones anteriores: [documento SIUa CPU-44/2017/7](https://idearagon.aragon.es/archivoSIUa/ConsultaDocumento?CODEXP=CPU-44%2F2017%2F7&FECHA=28%2F02%2F2017). La cartografía municipal tiene corte 2022, por lo que no se presenta como feed completo ni actualizado de cada actuación de planeamiento.

## Validación

- `python -m unittest municipio.test_alcorisa`: 2 tests correctos. Cubren la inclusión de un aviso no urbanístico con sus metadatos y una lectura paginada con deduplicación.
- Captura real mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, `rows=9`, `clicks=0`, `truncated=false`.
