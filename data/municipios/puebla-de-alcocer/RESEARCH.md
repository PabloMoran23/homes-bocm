# Puebla de Alcocer: captura de anuncios y planeamiento

## Fuentes oficiales consultadas

- [Sede electrónica, tablón Gestiona](https://puebladealcocer.sedelectronica.es/board/): tablón oficial del Ayuntamiento. La portada municipal enlaza a la [sede nueva](https://puebladealcocer.es/ver.php?pag=95).
- [Bandos y Edictos del Ayuntamiento](https://puebladealcocer.es/plantilla.php?enlace=bandosyedictos): página oficial municipal que inserta el [archivo público Bandomovil](https://www.bandomovil.com/web_widget.php?municipio=puebladealcocer). Este archivo pagina los avisos; cada ficha pública aporta texto, categoría, fecha y, cuando existe, imágenes o documentos adjuntos.
- [Anuncios en el BOP publicados por el Ayuntamiento](https://puebladealcocer.es/bop.php): página municipal específica que enlaza los avisos del [BOP de Badajoz](https://www.dip-badajoz.es/bop/). Se captura la lista municipal que expone esta página. El boletín provincial general no se incorpora como si fuera un tablón municipal.
- [Consulta de planeamiento de SITEX](https://sitex.juntaex.es/SITEX/planeamiento): registro público de la Junta de Extremadura, seleccionado por el municipio Puebla de Alcocer. Incluye instrumentos municipales y los registros territoriales de La Siberia devueltos en la consulta municipal.

## Captura de anuncios

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `_output_dir` establecido en `evidence/`. Resultados conservados en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

| Fuente | Páginas consultadas | Registros |
|---|---:|---:|
| Tablón Gestiona | 1 | 0 |
| Archivo Bandomovil embebido en Bandos y Edictos | 37 listados y 914 fichas | 914 |
| Página municipal «Anuncios en el BOP» | 1 lista y 3 fichas | 3 |
| Unión deduplicada | 956 páginas de anuncios/fichas | 917 |

El tablón Gestiona respondió correctamente con la tabla vacía y el mensaje público «No se han encontrado elementos»; el lector compartido confirmó una lectura vacía completa. No se tomó como único canal: Bandos y Edictos publica un archivo separado con avisos y el archivo del BOP es otra lista municipal oficial.

El archivo Bandomovil anunció 37 páginas (página 1 y página 37 enlazadas en el paginador); se recorrieron todas y se abrió cada ficha para recuperar la descripción extensa y los adjuntos. Los 914 registros tienen fecha de publicación documentada entre 2016-11-09 y 2026-12-06 y descripción. Se detectaron 799 enlaces de adjuntos en 664 fichas. Categorías originales: Info General 540, Cultura 297, Empleo 28, Deportes 27, Turismo 12, Educación 6 y Servicios Sociales 4. No se aplicaron filtros por tema, categoría ni fecha.

La lista municipal del BOP expuso 3 anuncios, con fecha y número de anuncio/expediente: 2026-03-23 (925/2026 y 926/2026) y 2026-04-29 (1502/2026). Se visitaron también las tres fichas enlazadas; cada ficha entrega el texto íntegro del anuncio y no mostró adjuntos enlazados. La página no presentó paginador ni controles de archivo adicionales durante la captura. El ámbito de esta lista es el espejo municipal enlazado desde la web oficial; no se recorrió el BOP provincial general.

Estado de la unión en `anuncios_state.json`: 917 filas, 36 avances de paginación y `complete: true`. No hubo páginas fallidas ni límite alcanzado en la captura final. Los 917 avisos tienen fecha y descripción; se encontraron 799 adjuntos en 664 fichas de Bandomovil. Los anuncios conservan categoría, título, descripción, fecha y enlaces de fuente; el BOP conserva además los expedientes visibles. Bandomovil no publica campo de procedimiento/expediente en las fichas listadas, por lo que queda vacío. Los IDs combinan identidad de fuente e identificador documental.

## Planeamiento urbanístico

SITEX es un registro oficial de la Dirección General de Urbanismo y Ordenación del Territorio de la Junta de Extremadura y publica estado de tramitación, fichas de instrumentos y referencias a publicaciones oficiales. La consulta en vivo seleccionada para el identificador municipal SITEX `147` devolvió 22 instrumentos: 6 vigentes, 10 no vigentes y 6 en trámite. Incluye dos registros del Plan Territorial de La Siberia y 20 instrumentos municipales. Se consultó la lista (GET de la página y POST público de resultados) y las 22 fichas, 24 páginas en total; el archivo `evidence/proyectos.jsonl` conserva 22 registros únicos y 9 enlaces a publicaciones DOE en 7 instrumentos.

Siete fichas contienen una fecha explícita de «publicación A.D.» en el catálogo, desde 1987-11-10 hasta 2011-03-03; no se derivaron fechas para los otros 15 registros. No hay geometría vinculada en la salida, que marca `geometry_status: unavailable` y `publication_ready: false`. Las fechas de trámites y el estado del plan se mantienen como metadatos de planeamiento, no como fechas de anuncios.

## Cobertura restante

- `licencias.enabled: false`: no se verificó un registro público municipal de licencias concedidas.
- `schedule.enabled: false` y `geocode.jitter_missing: false` conforme al alcance solicitado.
- El espejo municipal BOP sólo mostraba los tres enlaces descritos, sin paginación visible. No se interpreta la ausencia de otras publicaciones en esa página como una brecha del tablón; las publicaciones que no estén enlazadas allí y el BOP provincial general quedan fuera de ese espejo municipal capturado.
- La captura actual está completa para las páginas accesibles de estas fuentes; no se observaron errores, topes ni bucles.
