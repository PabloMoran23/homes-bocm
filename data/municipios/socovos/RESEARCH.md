# Socovos: fuentes municipales

Revisión y captura en vivo: 2026-12-06. El resultado reproducible está en [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl) y [evidence/anuncios_state.json](../../../evidence/anuncios_state.json).

## Tablón municipal

Fuente primaria: [Tablón de anuncios de la sede electrónica de Socovos](https://socovos.sedipualba.es/tablondeanuncios/), servido por Sedipualb@ de la Diputación de Albacete. La sede enlaza desde la [página oficial del Ayuntamiento](https://socovos.es/) y su propia ficha identifica al titular como AYUNTAMIENTO DE SOCOVOS. El tablón tiene dos listados públicos:

- [Anuncios en exposición](https://socovos.sedipualba.es/tablondeanuncios/default.aspx): 1 página, 22 anuncios en la captura.
- [Archivo público (`pub=false`)](https://socovos.sedipualba.es/tablondeanuncios/default.aspx?pub=false): 16 páginas seleccionables en el formulario público ASP.NET; se recorrieron todas, con 30 filas en las primeras 15 páginas y 26 en la última (476 anuncios).

Las dos vistas no compartían IDs en esta lectura. La unión contiene 498 anuncios de Sedipualb@. Se visitaron las 498 fichas públicas individuales (`anuncio.aspx?id=…`) para recuperar metadatos y adjuntos. La captura del runner informa `clicks: 18` (1 página actual, 16 del archivo y 1 índice municipal), `complete: true`, `rows: 500` y `truncated: false`.

La sede también enlaza el [RSS del tablón](https://socovos.sedipualba.es/tablondeanuncios/tablon_rss.aspx). En la lectura verificada mostró 20 elementos frente a las 22 filas del listado actual; se conserva como enlace útil, pero el listado HTML es la referencia de cobertura.

## Índice adicional del Ayuntamiento

La página municipal [Anuncios](https://socovos.es/anuncios/) expone una tabla de 3 enlaces. Uno apunta al anuncio Sedipualb@ 57399 y se deduplica por URL. Se conservan además las dos entradas enlazadas como publicaciones del índice: [SOCOVOS INFORMA](https://socovos.bandomovil.com/) y [BONO SOCIAL](http://socovos.es/bono-social/). El índice no publica fechas para esas dos entradas. Una visita recorrió la página y no encontró paginador.

El resultado deduplicado contiene **500 registros con 500 IDs estables**: 498 del tablón y 2 entradas adicionales del índice. Las fechas explícitas de publicación/exposición de los registros del tablón se conservaron como ISO `YYYY-MM-DD`: 498 tienen fecha, entre `2018-07-06` y `2026-11-25`; 491 muestran también fecha fin. Las fichas proporcionaron el código de anuncio en 498 registros, descripción en 147 y uno o más adjuntos en 495. No se expone un campo de expediente separado. Los enlaces de adjuntos apuntan a documentos públicos de la sede. Las páginas no exponen categoría o procedimiento asignados por anuncio; no se infirieron. Las dos entradas adicionales del índice no tienen fecha documentada.

## Límites de cobertura y fuentes relacionadas

La lectura terminó completa: las 22 filas actuales y las 476 filas de las 16 páginas del archivo respondieron y sus fichas pudieron consultarse. No se observó límite, página repetida ni fallo de lectura. El RSS tiene menos elementos que el listado HTML; por eso no se usa como sustituto del archivo. La página municipal Anuncios solo publica los tres enlaces descritos arriba y no se presenta como un segundo tablón exhaustivo.

El [BOP general de Albacete](https://www.dipualba.es/bop/) y el [Perfil del Contratante](https://contrataciondelestado.es/) son servicios provinciales/estatales separados, no tablones municipales ni archivos de ediciones municipales dedicadas; quedan fuera de esta captura según el alcance. Son útiles para consulta legal y contractual, pero no se reportan como feeds incompletos del tablón.

La sede incluye referencias y documentos históricos de planeamiento, por ejemplo [Normas Subsidiarias en vigor de Socovos](https://socovos.sedipualba.es/tablondeanuncios/anuncio.aspx?id=28806), pero no se verificó un feed municipal fiable y actualizado de actuaciones o expedientes de planeamiento. Por ello `proyectos.enabled: false`. `licencias.enabled: false` y `schedule.enabled: false`; la geocodificación mantiene `jitter_missing: false`.
