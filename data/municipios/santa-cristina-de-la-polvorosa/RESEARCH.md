# Santa Cristina de la Polvorosa — research

## Fuentes de anuncios

- Tablón oficial municipal Gestiona: <https://aytosantacristinadelapolvorosa.sedelectronica.es/board/>.
- Sede oficial y portada que enlaza al tablón: <https://aytosantacristinadelapolvorosa.sedelectronica.es/info.0>.
- Captura con el lector compartido Gestiona (`anuncios.enabled: true`): dos anuncios en la respuesta inicial, cero clics de paginación, `truncated: false`. Se conservan todos los resultados sin filtros: uno de urbanismo y otro no urbanístico.
- La sede mostraba enlaces de «Más publicaciones» en la portada indexada, pero la página redirigía en bucle al comprobarla directamente. El tablón público `/board/` sí respondió con HTTP 200 y fue capturado; no se identificó un archivo separado de anuncios históricos desde el tablón accesible. La portada indexada no acredita que el listado histórico siga accesible.

## Captura revisada

- `https://aytosantacristinadelapolvorosa.sedelectronica.es/preview-document/172be712-bfaa-4d12-af31-068300681cbf` — «Anuncio en el [Boletín Oficial de Castilla y León/Diario]», expediente `431/2026`, procedimiento «Planeamiento de Desarrollo», categoría «Urbanismo», descripción «Anuncio Aprobación inicial Estudio Detalle», fecha de publicación `2026-10-15`.
- `https://aytosantacristinadelapolvorosa.sedelectronica.es/preview-document/a3378dd5-de82-42a9-ab1a-a29cacaf9e9a` — «LISTA CANDIDATOS A JURADOS. PUBLICACION», expediente `628/2024`, procedimiento «Procedimiento Genérico», categoría «Anuncios», descripción sobre la lista provisional de candidatos a jurado, fecha de publicación `2024-10-15`.
- Las fechas y metadatos anteriores son los que presenta el tablón; no se derivan fechas de documentos enlazados.

## Otras fuentes y cobertura

- La Diputación de Zamora publica un BOP general. No se incluye como fuente de anuncios porque no es un tablón municipal dedicado. La sede Gestiona enlaza al perfil del contratante como servicio aparte; tampoco forma parte de este tablón.
- La Junta de Castilla y León mantiene un archivo oficial documental de planeamiento (<https://servicios.jcyl.es/PlanPublica/default_plau.do>), con expedientes documentales, pero no se verificó un listado municipal completo y actualizado apto para producir un feed incremental de proyectos. Por ello `proyectos.enabled: false`; la captura de anuncios sigue recogiendo los avisos de urbanismo publicados en el tablón.
- Sin feed público verificado de licencias. `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Limitaciones

La captura cubre el tablón actual expuesto en la sede Gestiona. No se pudo comprobar una sección histórica independiente porque la portada redirigía en bucle; si el ayuntamiento ofrece un archivo público por otra ruta, requiere revisión. La lectura actual fue completa según el propio paginador Gestiona (sin páginas adicionales).
