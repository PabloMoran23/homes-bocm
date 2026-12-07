# Sabiñánigo — INE 22199

Verificación y captura pública: 2026-12-07. Las páginas oficiales se leyeron
sin iniciar sesión ni modificar datos.

## Tablón municipal y archivo

- [Sede Electrónica municipal](https://sabinanigo.sedipualba.es/default.aspx)
- [Anuncios actualmente publicados](https://sabinanigo.sedipualba.es/tablondeanuncios/default.aspx)
- [Histórico de anuncios retirados / archivo](https://sabinanigo.sedipualba.es/tablondeanuncios/default.aspx?pub=false)
- [RSS oficial del tablón](https://sabinanigo.sedipualba.es/tablondeanuncios/tablon_rss.aspx)

El tablón es Sedipualba, no Gestiona. La lista vigente muestra las fechas de
exposición y lleva a una ficha pública por anuncio; la ficha muestra el código
del anuncio, el sello de tiempo y los adjuntos. La lista histórica tiene filtros
de año y un selector paginado. Se consultaron todos los años que ofrece (2011 a
2026) y todas sus páginas: 2024 tuvo 7 páginas / 190 avisos, 2025 tuvo 8 / 231,
2026 tuvo 6 / 159; 2011–2023 devolvieron el mensaje oficial «No se han
encontrado anuncios». En total fueron 34 envíos de filtros/paginación y 580
avisos históricos únicos. La vista vigente aportó 17 avisos y el RSS se leyó y
deduplicó contra ambas listas. El tablón produjo 597 avisos únicos, desde
2024-01-09 hasta 2026-11-27.

Se abrieron las 597 fichas municipales para conservar metadatos y adjuntos. Las
597 tienen código de anuncio, fechas de publicación y fin, sello de tiempo y al
menos un enlace de documento. El tablón no presenta campos separados de
categoría o procedimiento en sus filas ni fichas; no se dedujeron esos valores
del título. Los IDs estables incorporan el identificador Sedipualba. Incluye
avisos municipales y los que el Ayuntamiento publica desde BOPH/BOPHU/BOE, porque
están replicados en el tablón dedicado. No se consultó el BOP provincial general
ni el servicio general de contratación como fuentes independientes.

## Otros documentos oficiales de exposición pública

- [Textos normativos en tramitación](https://www.xn--sabinigo-cza3n.es/textos-normativos-en-tramitacion)
- [Documentos sometidos a exposición pública](https://www.xn--sabinigo-cza3n.es/documentos-sometidos-a-exposicion-publica)

La primera página declara que no hay textos normativos actualmente en
tramitación, pero expone una carpeta de cuatro resoluciones de consulta pública.
Se capturaron como documentos oficiales adicionales (IDs estables de documento,
categoría de la carpeta y enlace a cada archivo). Esa página no acredita fechas,
por lo que se dejaron vacías. La página de documentos sometidos a información
pública indica que no hay documentos actuales; se comprobó como lista vacía. La
unión final incluye cuatro documentos de transparencia además de los 597 avisos:
601 registros, sin IDs duplicados ni páginas fallidas (`truncated: false`).

## Planeamiento y licencias

- [Página municipal del PGOU](https://www.xn--sabinigo-cza3n.es/plan-general-de-ordenacion-urbana)
- [Inventario oficial de Planeamiento de Aragón (SIUa), Sabiñánigo](https://idearagon.aragon.es/SIUa/archivo/buscador?CARPETA=22199_Sabinanigo&CMUNIINE=22199)
- [Fila de inventario SIUa consultada](https://idearagon.aragon.es/inventarioSIUa/inventarioSIUA.jsp?CARPETA=22199_Sabinanigo&CMUNIINE=22199)

La página municipal enlaza el archivo SIUa de Aragón. La fila verificable de
SIUa confirma el PGOU de Sabiñánigo: aprobación 2006-03-01, publicación del
acuerdo 2006-04-17 y publicación de normas 2007-08-31; ofrece enlaces a los
documentos oficiales. Se conserva como un registro de planeamiento separado de
los anuncios. SIUa indica 25 modificaciones en el inventario; este adaptador no
convierte cada modificación en un proyecto independiente. No se encontró
geometría enlazada a la fila PGOU: coordenadas y geometría quedan vacías, y la
publicación del proyecto no está lista para mapa. No se verificó un registro
público de licencias concedidas; licencias y schedule están desactivados,
`geocode.jitter_missing` es falso.

## Evidencia y validación

La captura local solicitada está en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`; el resultado de planeamiento está en
`evidence/proyectos.jsonl`. El estado de anuncios marca 601 filas y
`complete: true`; los anuncios nuevos quedan `pendiente` para clasificación.
Las fechas sin acreditar en las cuatro resoluciones de transparencia no se
rellenaron.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sabinanigo`
ejecuta las pruebas deterministas de anuncios no urbanísticos, listado actual,
filtros por año, paginación, detalles, archivo normativo y el registro PGOU.
