# Higueruela: fuentes y captura municipal

## Fuentes oficiales consultadas

- [Web oficial del Ayuntamiento](https://higueruela.es/). Sus enlaces al tablón dirigen a la sede Sedipualba.
- [Tablón electrónico: anuncios publicados](https://higueruela.sedipualba.es/tablondeanuncios/default.aspx). Listado general de todas las áreas, con selector de páginas y acceso público a cada anuncio.
- [Histórico de anuncios retirados](https://higueruela.sedipualba.es/tablondeanuncios/default.aspx?pub=false). Archivo público del mismo tablón; ofrece filtro de áreas/años y selector de páginas. La lectura deja los filtros en “todas las áreas” y “todos los años”.
- [RSS oficial del tablón](https://higueruela.sedipualba.es/tablondeanuncios/tablon_rss.aspx). Fuente complementaria; sus registros se unen por el código oficial de anuncio.
- Los detalles enlazados desde cada anuncio son del mismo tablón, en `https://higueruela.sedipualba.es/tablondeanuncios/anuncio.aspx?id=<código>`, con documentos públicos en `https://higueruela.sedipualba.es/tablondeanuncios/documento.aspx?...`.

La sede muestra dos áreas para filtrar (“General” y “TRANSPARENCIA-GENERAL”), pero el listado sin filtro ya reúne ambas y no publica el área asignada junto a cada fila. No se asigna una categoría o procedimiento que el registro no expone. Cada detalle aporta el código, título, sello de tiempo y documentos adjuntos; cuando la página ofrece descripción, se conserva. Las fechas proceden del periodo de exposición explícito y del sello de la sede.

## Límites de alcance

El Boletín Oficial de la Provincia de Albacete (`https://www.dipualba.es/bop/`) es un boletín provincial general, no un espejo municipal dedicado. No se incorpora como feed independiente. Los anuncios municipales publicados también en el tablón de Higueruela sí entran por el propio tablón. Los servicios de contratación independientes tampoco son parte de esta captura. La sede ofrece una versión accesible por anuncio, pero es una representación del mismo registro, no una fuente adicional.

La web municipal enlaza el tablón, pero en la revisión no se encontró un inventario o feed municipal fiable y separado de planeamiento/proyectos. Los anuncios urbanísticos publicados por el Ayuntamiento se capturan en la lista general junto al resto de avisos; no se ha creado una salida de proyectos a partir de ellos. Por ese motivo `proyectos.enabled` y `licencias.enabled` están desactivados. No se verificó un registro público de licencias ni una geometría municipal de proyectos.

## Captura de evidencia

Lectura pública de solo lectura ejecutada con `municipio.anuncios_runner.update` el 2026-12-06. Evidencia local en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Estado: completa (`complete: true`, `truncated: false`), 600 anuncios únicos y 622 páginas/recursos visitados.
- Listado vigente: 2 páginas.
- Histórico público: 19 páginas.
- RSS: 1 recurso; unión deduplicada con las dos listas.
- Detalles públicos consultados: 600, uno por código de anuncio.
- Fechas de publicación/exposición inicial disponibles: 600; rango observado 2016-10-07 a 2026-12-03.
- Fechas finales de exposición disponibles: 588; sello de publicación disponible: 600.
- Código/expediente del anuncio: 600; anuncios con enlaces a adjuntos: 600; descripción con texto: 189.
- Categoría y procedimiento originales: no aparecen como campos por anuncio en las páginas públicas examinadas.

Las capturas nuevas quedan con `clase: pendiente`, conforme al flujo común. Las fechas no documentadas permanecen vacías. Los IDs combinan el código del municipio y el código oficial del anuncio.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_higueruela` ejecutó 3 pruebas correctamente. Incluyen un aviso general no urbanístico, fechas ISO y la navegación de una segunda página del listado mediante el selector del portal.
