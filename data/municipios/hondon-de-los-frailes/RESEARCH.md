# Hondón de los Frailes — fuentes y captura

## Tablón municipal

- Fuente oficial configurada: [Tablón de anuncios de la Sede Electrónica](https://hondondelosfrailes.sedelectronica.es/board/).
- La web municipal enlaza directamente ese tablón desde su [página principal](https://www.hondondelosfrailes.es/). La sede usa Gestiona; el adaptador delega la lectura en `municipio.gestiona_board.read_board` y no filtra por tema, categoría ni fecha.
- Acceso verificado el 2026-12-06: respuesta HTTP 200, una página con 7 filas y ningún control «Mostrar más», paginador o enlace a archivo histórico. Captura completa del tablón público vigente: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; HTML de evidencia: `evidence/board-page.html`. La lectura tuvo 0 clics, `truncated=false`, `complete=true`.
- Fechas de publicación expresas: 2025-02-17, 2026-10-20, 2026-10-21, 2026-11-05, 2026-11-25, 2026-12-02 y 2026-12-03. No se asignaron fechas finales: la tabla no las ofrece.
- Metadatos de origen incluidos cuando se publican: UUID del documento en el ID estable Gestiona, título, URL oficial de previsualización, expediente, categoría, procedimiento y descripción. Las siete filas tienen expediente, categoría y procedimiento; la URL de previsualización enlaza el documento publicado. Las siete quedan `pendiente` de clasificación por el pipeline.
- No se encontró un archivo histórico en la sede ni otro tablón municipal dedicado. La página [Noticias](https://www.hondondelosfrailes.es/noticias/) y los archivos mensuales del sitio son actualidad editorial general, no un tablón municipal ni un espejo dedicado; por eso no se mezclan en la captura. La portada expone una lista paginada de actualidad, también distinta del enlace explícito al tablón.
- No se incorporó el BOP de Alicante general ni la plataforma independiente de contratación. No se verificó un boletín o archivo de ediciones dedicado exclusivamente a Hondón de los Frailes.

## Planeamiento

- La página municipal [Plan General Estructural — Versión Final](https://www.hondondelosfrailes.es/el-ayuntamiento/plan-general-estructural-de-hondon-de-los-frailes/) publica el enlace al documento de información pública en el D.O.G.V. y los documentos del plan. Se verificaron 77 enlaces PDF oficiales de esa página; el adaptador produce un registro del PGE con esos documentos en `evidence/proyectos.jsonl`.
- La página no documenta una fecha de publicación ni expone otros expedientes urbanísticos activos. La fecha se deja vacía y no se infiere del directorio de carga de los PDF. El registro no incluye geometría, al no estar verificada.
- La fuente acredita el instrumento de planeamiento vigente, pero no es un inventario de licencias; por eso `licencias.enabled=false`. La captura de anuncios sigue siendo independiente de este registro.

## Otras páginas verificadas

- [Inicio de la sede electrónica](https://hondondelosfrailes.sedelectronica.es/) respondió HTTP 200 y redirigió a `/info.0`; confirma enlaces al tablón y otros servicios.
- [Web municipal](https://www.hondondelosfrailes.es/) respondió HTTP 200 y expone acceso al tablón y publicaciones de actualidad.
- [Archivo de noticias](https://www.hondondelosfrailes.es/noticias/) respondió HTTP 200; es archivo general del sitio, no fuente presentada como tablón oficial.
- [Plan General Estructural](https://www.hondondelosfrailes.es/el-ayuntamiento/plan-general-estructural-de-hondon-de-los-frailes/) respondió HTTP 200; es la fuente de planeamiento incluida aparte.

No se observaron páginas fallidas, límites, bucles ni fallos intermedios en la lectura del tablón.
