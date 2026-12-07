# Caparroso: fuentes y cobertura

## Tablón y archivo de anuncios

- Tablón oficial Sedipualba: https://sedeelectronica.caparroso.es/tablondeanuncios/
- Vista de anuncios publicados: https://sedeelectronica.caparroso.es/tablondeanuncios/default.aspx
- RSS oficial (réplica de los anuncios vigentes): https://sedeelectronica.caparroso.es/tablondeanuncios/tablon_rss.aspx
- Archivo público de publicaciones finalizadas: https://sedeelectronica.caparroso.es/tablondeanuncios/default.aspx?pub=false
- Archivo de la anterior sede municipal alojada por ANIMSA: https://caparroso.animsa.es/anuncios/
- Entrada antigua conservada en ese archivo: https://caparroso.animsa.es/anuncios/publicacion-sede-electronica-del-ayuntamiento-de-caparroso/

La sede actual expone un listado de avisos vigentes sin paginación visible; el RSS oficial confirma los mismos siete elementos vigentes. La opción «Obtener certificados de publicación» abre `default.aspx?pub=false`, un archivo público con selector ASP.NET de 16 páginas. El adaptador recorre las 16 páginas sin filtros y abre los detalles de cada aviso para conservar código, sello de publicación y documentos adjuntos. La lista vigente y el archivo se unen por el identificador de anuncio para no duplicar avisos. También se incorpora la entrada que conserva el antiguo archivo municipal de ANIMSA.

## Captura comprobada

Captura local ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- Estado: `ok`, completa; 479 anuncios, 497 peticiones/lecturas de página y detalle, `truncated=false`.
- Páginas de listados visitadas: 1 vista de vigentes, 16 páginas del archivo público de la sede actual y 1 página del archivo ANIMSA. Se visitaron además los detalles individuales de los 479 registros.
- Distribución deduplicada: 7 vigentes, 471 del archivo histórico de la sede actual y 1 del archivo ANIMSA.
- Fechas de publicación expresas: 479/479, entre 2020-08-21 y 2026-12-04. Fechas de fin de exposición expresas: 478/479, entre 2023-03-30 y 2027-02-04. Para el archivo histórico Sedipualba, las fechas de publicación van de 2023-03-16 a 2026-11-23 y las fechas fin de 2023-03-30 a 2026-12-01. La entrada ANIMSA no muestra fecha de fin.
- Adjuntos públicos: 840 enlaces en 478 registros. Se conserva el nombre que muestra la sede y el enlace absoluto de descarga.
- La sede actual muestra el rango de exposición, el código del anuncio y los documentos. No muestra categoría ni procedimiento por aviso en la lista ni en la ficha consultada; esos campos se dejan vacíos. La entrada histórica ANIMSA sí muestra categoría «Otros anuncios» y queda preservada junto a su descripción.
- Los registros de la nueva captura quedan `pendiente` para clasificación posterior, incluidas las categorías de empleo, fiscalidad, contratación y otros asuntos.

La sede y el archivo devuelven contenido público y confirmaron sus páginas de listado; no se detectaron bucles, páginas fallidas ni límites alcanzados durante la captura. El fichero de evidencia de la ejecución está en `evidence/anuncios.jsonl` y el resumen en `evidence/anuncios_state.json`.

## Planeamiento y fuentes separadas

No se verificó un inventario o feed municipal fiable y diferenciado de planeamiento; por eso `proyectos.enabled` queda en `false`. Los anuncios urbanísticos que aparezcan en el tablón general sí entran en la captura indiscriminada anterior. El BON de Navarra y los servicios generales de contratación son publicaciones/feed separados; quedan fuera del tablón municipal y no se consideran una carencia de esta captura.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_caparroso` — 4 pruebas correctas, incluyendo un aviso no urbanístico, paginación y adjuntos.
