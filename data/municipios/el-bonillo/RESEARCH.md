# El Bonillo: fuentes y cobertura

## Tablón municipal

Fuente oficial: [Sede Electrónica del Ayuntamiento de El Bonillo](https://elbonillo.sedipualba.es/) en la plataforma provincial Sedipualb@. La web municipal enlaza el mismo tablón en [Tablón de Anuncios](https://elbonillo.es/); no se encontró una segunda réplica municipal independiente.

El adaptador consulta las tres vistas públicas que expone el tablón:

- [Anuncios publicados](https://elbonillo.sedipualba.es/tablondeanuncios/default.aspx): 7 páginas, 187 avisos expuestos en la captura.
- [Histórico de anuncios retirados](https://elbonillo.sedipualba.es/tablondeanuncios/default.aspx?pub=false): 47 páginas, 1.382 avisos en el histórico accesible. Se conserva `pub=false` en cada postback de paginación.
- [RSS oficial](https://elbonillo.sedipualba.es/tablondeanuncios/tablon_rss.aspx): 20 entradas comprobadas, todas incluidas también en los listados paginados. Se integra como fuente adicional y se deduplica por el ID oficial del anuncio.

No se aplican filtros de área, materia o fecha. Cada detalle público se consulta para recoger los enlaces documentales, el sello de tiempo de publicación y el texto visible. La captura del 6 de diciembre de 2026 reunió 1.569 IDs únicos (187 vigentes y 1.382 retirados), visitó 54 páginas de listados y el RSS, y consultó 1.569 páginas de detalle. Se guardó la evidencia HTML de esas páginas y el XML RSS bajo `evidence/anuncios/`. La salida local está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el estado es `complete: true`, sin páginas ni detalles fallidos.

Metadatos observados en esa captura:

- Fechas de exposición inicial: 1.569; fechas de publicación según sello temporal: 1.569; fecha final de exposición: 1.449. El intervalo de fechas de sello va de `2014-03-11` a `2026-12-04`.
- Expediente incluido cuando aparece literalmente en el título: 322.
- Enlaces a documentos oficiales: 2.365 distribuidos en 1.528 anuncios.
- El tablón no ofrece categoría, procedimiento ni descripción en campos identificables de sus listas o detalles. Se conserva el texto visible del detalle; no se infieren esos campos.
- Las fechas de exposición se guardan aparte de la fecha obtenida del sello. Los avisos sin fecha final explícita no reciben una fecha inventada.

El lector asigna IDs estables `sedipualba-elbonillo-<id oficial>`, conserva URLs HTTPS absolutas del detalle y de adjuntos, y marca todas las capturas como `pendiente` para clasificación posterior. La captura cubre el tablón municipal y su archivo histórico. El BOP provincial general y el perfil/plataforma de contratación son fuentes independientes, no partes omitidas del tablón municipal.

## Planeamiento y proyectos

La web municipal enlaza el [documento oficial del Plan de Ordenación Municipal (POM)](https://elbonillo.sedipualba.es/segex/documentoexpediente.aspx?abrir=True&id=6086148). Es un documento de planeamiento, no un registro o feed de expedientes/proyectos. No se encontró una lista pública fiable de proyectos urbanísticos municipales con estados o actualizaciones; por ello `proyectos.enabled: false`. El enlace al POM se conserva aquí como referencia y no se presenta como un feed de proyectos. No se verificó un registro público de licencias, así que `licencias.enabled: false`; la planificación de agenda también queda desactivada.
