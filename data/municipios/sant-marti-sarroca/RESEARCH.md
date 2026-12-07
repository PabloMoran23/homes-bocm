# Sant Martí Sarroca: fuentes y captura

## Fuentes oficiales de anuncios

1. **e-Tauler AOC**, enlazado desde la página municipal [Anuncis / Edictes (e-tauler)](https://www.santmartisarroca.cat/ajuntament/informacio-oficial/anuncis-edictes): [tablón público](https://tauler.seu-e.cat/inici?idEns=822700000), entidad `822700000`. La página explica que es el servicio certificado de publicación de edictos del Consorci AOC. El lector consulta la API pública del mismo tablón, sin autenticación: `POST /api/edictes` con `state=0`, búsqueda vacía, sin conceptos y sin filtro de destacados. La respuesta anuncia el total y permite recorrer páginas `page=0..19` (`size=25`); ese estado incluye tanto publicaciones vigentes como el histórico (`amagarHistoric=false`). Se consulta además el detalle y la evidencia firmada de cada edicto.
2. **Bans i avisos municipal**, una lista independiente del e-Tauler, expuesta en [la web del Ayuntamiento](https://www.santmartisarroca.cat/ajuntament/informacio-oficial/bans-i-avisos/). El índice ofrece 30 páginas (`?pag=2` … `?pag=30`); se recorrieron todas y se visitaron los artículos enlazados. Incluye avisos de distintos temas (por ejemplo, empleo, servicios y comunicaciones municipales), por lo que se conserva sin filtrar por categoría o palabras clave. El bloque “Avisos” de la portada enlaza a este contenido, no a otra fuente separada.

La unión elimina solo duplicados entre ambas listas cuando coinciden título normalizado y fecha explícita; se conserva el registro del e-Tauler, que aporta evidencia firmada. Los IDs conservan la identidad de origen: `etauler-822700000-{id_edicte}` y `santmartisarroca-web-{sha256(url)}`.

## Captura local

Lectura en vivo realizada el 5 de diciembre de 2026 con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`.

- e-Tauler: 491 registros comunicados por la API; 20 páginas de listado recorridas, más detalle y evidencia de los 491 edictos.
- Web municipal: 30 páginas de índice; 355 artículos visitados.
- Resultado deduplicado: 845 anuncios (491 del e-Tauler y 354 de Bans i avisos). Los 491 identificadores oficiales del e-Tauler se conservaron; un artículo web coincidía con una publicación del tablón.
- `anuncios_state.json`: `complete: true`, `truncated: false`, `clicks: 50` (20 páginas e-Tauler y 30 páginas del archivo municipal).
- Fechas de publicación explícitas: 845/845, desde 2018-10-17 hasta 2026-12-04. Fecha de retirada/exposición del e-Tauler: 485/491; los otros seis edictos no la proporcionan.
- El detalle/evidencia de e-Tauler aporta descripción, clasificación, expediente y nombre de fichero en 491/491 registros. Se conservaron los enlaces oficiales a documentos/diligencias y adjuntos cuando la fuente los expone. Los artículos de la web conservan su descripción visible y enlaces a adjuntos identificables.
- No se detectaron errores de páginas ni límites durante esta captura. `evidence/anuncios.jsonl` contiene 845 registros con IDs únicos.

## Cobertura y fuentes relacionadas

El [BOPB](https://bop.diba.cat/) publica edictos provinciales y puede ser útil para consulta, pero es el boletín general de Barcelona, no un espejo municipal dedicado; no se incorpora como otro feed. El perfil del contratante/contractació también es un servicio separado y queda fuera de esta captura. No se marca el tablón municipal como incompleto por omitirlos.

La sección municipal de [planeamiento urbanístico](https://seu-e.cat/ca/web/santmartisarroca/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) remite al [RPUC de la Generalitat](https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/llistatResultats) y al [MUC](https://dtes.gencat.cat/muc-visor/AppJava/home.do). Son registros oficiales útiles para consultar los instrumentos vigentes, no un flujo municipal verificable de proyectos en tramitación con registros de actuación y fechas que se puedan sincronizar en el formato normal de proyectos. Por ello `proyectos.enabled: false`; los anuncios de modificaciones sometidas a información pública sí se capturan desde los dos tablones/listados anteriores. `licencias.enabled` y `schedule.enabled` siguen desactivados; no se inventan coordenadas y `geocode.jitter_missing` es `false`.

El resultado conserva 1.081 enlaces a documentos/adjuntos en 589 anuncios. Los 491 anuncios del e-Tauler tienen clasificación, expediente y fichero registrados; las páginas de Bans i avisos no publican categoría ni fecha de retirada de exposición, y esos campos quedan vacíos. La única coincidencia entre fuentes fue colapsada con el registro del e-Tauler.
