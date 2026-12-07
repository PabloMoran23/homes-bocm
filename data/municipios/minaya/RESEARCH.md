# Minaya: fuentes municipales

## Anuncios oficiales

Fuente principal: [Sede Electrónica del Ayuntamiento de Minaya](https://minaya.sedipualba.es/default.aspx), cuyo menú enlaza el [Tablón de anuncios](https://minaya.sedipualba.es/tablondeanuncios/default.aspx). El [sitio municipal](https://www.minaya.es/index.html) también enlaza ese mismo tablón. Ambas referencias conducen a Sedipualb@; no son feeds independientes.

El lector recorre las dos listas públicas del tablón, sin filtros por tema, área o fecha:

- [Anuncios publicados](https://minaya.sedipualba.es/tablondeanuncios/default.aspx): 1 página, 29 filas en la captura.
- [Histórico de anuncios retirados](https://minaya.sedipualba.es/tablondeanuncios/default.aspx?pub=false): 8 páginas. La sede ofrece la paginación mediante un selector ASP.NET público; el lector usa su postback de solo lectura y valida el número de página devuelto. Las 8 páginas contienen 240 filas.
- La unión deduplicada por el código de anuncio de Sedipualb@ contiene 240 registros: 29 también aparecen en la lista de publicados y 211 adicionales proceden del histórico. Se visitaron las 9 páginas de lista y los 240 detalles, 249 páginas HTTP en total. `anuncios_state.json` registra `complete: true`; no hubo páginas ni detalles fallidos.

Cada anuncio tiene un identificador estable `minaya-sedipualba-<código>`, URL absoluta de detalle y código oficial. La fuente documentó fecha de exposición inicial en 240/240 registros, fecha de fin en 216/240 y sello de publicación en 240/240. Las fechas iniciales/sellos abarcan 2016-10-06 a 2026-10-07; los fines de exposición documentados abarcan 2016-10-26 a 2099-01-01. Se conservaron 416 enlaces a documentos adjuntos en 238 anuncios. El detalle incluía descripción en 124 anuncios. No expone campos de categoría ni procedimiento en los registros revisados; no se completan por inferencia. Las nuevas capturas quedan como `pendiente` para clasificación posterior.

La sede ofrece además [RSS](https://minaya.sedipualba.es/tablondeanuncios/tablon_rss.aspx), útil como aviso alternativo: devolvió 20 elementos y los 20 están dentro de la unión capturada. El RSS tiene menos elementos que las listas HTML, por lo que no se usa como inventario completo. El enlace “Obtener certificados de publicación” lleva a la lista histórica ya capturada. El perfil de contratante aparece enlazado desde la sede a la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/); es un servicio separado y no se suma al tablón. No se identificó un boletín municipal separado ni una réplica oficial provincial dedicada a Minaya. El BOP general de Albacete queda fuera del alcance indicado.

## Planeamiento y otros outputs

La Consejería de Fomento de Castilla-La Mancha publica el [Sistema de Información Urbana](https://urbanismo.castillalamancha.es/planeamiento/sistema-de-informacion-urbana) y un [visor de planeamiento municipal](https://mapasjccmold.maps.arcgis.com/apps/webappviewer/index.html?id=e97e8c22f2044b1187051687f8f64d88). Su capa de consulta pública [Planeamiento_Municipal/MapServer/0](https://geoservicios.castillalamancha.es/arcgis/rest/services/Vector/Planeamiento_Municipal/MapServer/0) devuelve una ficha para `COD_INE=02048`: `NNSS-B`, “Normas Subsidiarias tipo b”, aprobación `1983-04-25`, última actualización del registro `2018-03-09`, con descarga disponible en [02048_MINAYA.zip](https://ficheroscomunes.castillalamancha.es/planeamiento/ALBACETE/02048_MINAYA.zip). El endpoint marcó `DISPONIBLE=SI`; la URL del ZIP respondió HTTP 200 (`application/zip`) en la comprobación, sin descargar el archivo de 73 MB.

El output `proyectos` queda habilitado y recoge esa ficha como instrumento municipal. La propia Consejería advierte que su depósito puede no incluir documentación aprobada por los ayuntamientos ni modificaciones no refundidas; por tanto la fecha de actualización antigua se conserva y no se presenta la ficha como inventario completo de modificaciones o actuaciones individuales. La geometría del servicio es el límite municipal y no se atribuye a un proyecto individual. La captura local de proyectos guardó 1 ficha en `evidence/proyectos.jsonl`. No se habilitan licencias ni calendario; `geocode.jitter_missing` se mantiene en `false`.

## Evidencia de captura

Captura de solo lectura ejecutada mediante `municipio.anuncios_runner.update` el 2026-12-06, con `manifest._output_dir` dirigido a `evidence/`. Resultó en 240 anuncios, 249 páginas visitadas y `truncated: false`. Los JSONL conservan URLs de lista, detalles, fechas acreditadas, descripciones disponibles y adjuntos. `python -m unittest municipio.test_minaya` pasó 3 pruebas, incluyendo un aviso de pleno ajeno a urbanismo y la paginación. La prueba determinista está en `municipio/test_minaya.py`.
