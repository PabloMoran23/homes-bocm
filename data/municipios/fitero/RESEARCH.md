# Fitero — INE 31105

Verificación y captura pública: **2026-12-06**. No había borrador previo en el workspace.

## Fuentes oficiales de anuncios

- [Tablón de Noticias](https://fitero.es/tablon/) es la página municipal enlazada y rotulada como tablón. Su página expone 50 tarjetas de publicaciones WordPress en esta lectura.
- [Archivo municipal de la categoría Tablón](https://fitero.es/category/tablon/) es la lista histórica paginada. La interfaz indica 211 páginas. El API público oficial de WordPress, [categoría Tablón](https://fitero.es/wp-json/wp/v2/categories?slug=tablon), identifica la categoría 45 y declara 2.109 publicaciones; el endpoint paginado de [publicaciones de esa categoría](https://fitero.es/wp-json/wp/v2/posts?categories=45&per_page=100&page=1) expone las mismas páginas en lotes de hasta 100 y sus metadatos completos.
- El portal municipal enlaza además la [Sede Electrónica](https://fitero.tecsoluciones.es/). La portada pública ofrece trámites y servicios, no otro tablón ni archivo de anuncios. El intento de abrir una ruta de tablón no listada públicamente redirigió a identificación; no se intentó acceder con credenciales.
- [Ayuntamiento](https://fitero.es/ayuntamiento/) contiene enlaces a avisos, licitaciones y documentos. Se conserva como pista de navegación, no como una segunda lista general: las licitaciones de Navarra son un servicio de contratación separado y no un espejo municipal del tablón.

La categoría «Tablón» es la lista dedicada a publicaciones municipales. Se capturan todos sus posts sin filtro por tema, categoría secundaria o fecha, incluidos empleo, avisos de cobro, cultura, deporte y cualquier otra materia. La página destacada se une por ID WordPress y se deduplica. En la lectura verificada sus 50 publicaciones ya estaban dentro de las 2.109 de la categoría.

No se incorpora el [Boletín Oficial de Navarra](https://bon.navarra.es/es/), que es un boletín provincial general y no un archivo municipal dedicado a Fitero. Tampoco se incorporan los servicios generales de contratación enlazados desde la web. Esto no se considera una omisión del tablón municipal.

## Captura y metadatos

Ejecución real de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. El resultado escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Lista histórica: categoría 45, 2.109 publicaciones declaradas y recorridas por 22 páginas REST (100 por página, última parcial); la categoría declara 2.109 registros. Se solicitaron además la página de destacados, la categoría y los nombres de categorías asignadas.
- Página de destacados: 50 tarjetas post, unidas por identificador estable y sin registros adicionales en esta lectura.
- Total: **2.109 anuncios únicos**, todos con ID `fitero-wp-<id>`; **0 páginas fallidas**, `truncated: false`, `complete: true`.
- Fechas de publicación WordPress presentes en las 2.109 filas: **2015-07-01 a 2026-11-16**. Se conserva la fecha de publicación documentada por el CMS; no se deriva otra fecha del contenido ni de la captura.
- Las publicaciones conservan URL oficial, título, ID de documento, categorías WordPress originales, descripción y enlaces de adjuntos cuando están presentes. Hay descripción en 2.024 filas y adjuntos en 1.754. La fuente no ofrece expediente ni procedimiento para estas filas; no se inventan.
- Ejemplo no urbanístico incluido: «Aviso cobro – Agua (septiembre y octubre)», publicado 2026-11-16, con enlace a su PDF oficial.

La salida contiene todas las publicaciones de la categoría Tablón visibles al momento de la captura. No se encontró un índice separado de anuncios históricos por tipo ni se presenta el BON general como sustituto. La sede electrónica pública no expone un segundo tablón accesible. Las tarjetas destacadas y el archivo se deduplican por el ID WordPress.

## Planeamiento, licencias y calendario

No se verificó un feed fiable de expedientes de planeamiento: las páginas municipales halladas sobre el Plan General son información y documentos puntuales, no un registro consultable completo de proyectos. Por ello `proyectos.enabled: false`. Licencias y calendario también quedan desactivados; no se halló un registro público de licencias concedidas ni un calendario oficial de expedientes. `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fitero -v`: **2 pruebas aprobadas**. Incluyen paginación, deduplicación, metadatos de un aviso no urbanístico, adjunto, y `truncated` ante una página fallida.

Captura íntegramente de solo lectura. No se usaron cuentas, ni se escribió en sistemas externos.
