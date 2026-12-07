# Galaroza: fuentes de publicaciones municipales

Investigación y captura: 2026-12-06. Alcance: publicaciones oficiales del
Ayuntamiento de Galaroza y sus espejos municipales dedicados.

## Tablón oficial

- Fuente principal: [Tablón de anuncios de la Sede Electrónica de Galaroza](https://galaroza.sedelectronica.es/board/), plataforma Gestiona. En el momento de la captura la página devolvió anuncios y no mostró un control de más páginas; el lector compartido Gestiona recorrió la página hasta el final (`clicks=0`, `truncated=false`).
- La sede municipal enlaza el tablón desde su [página de inicio](https://galaroza.sedelectronica.es/). La web municipal remite a la misma sede. No se halló un tablón municipal dedicado adicional alojado por la Diputación de Huelva.
- Captura en `evidence/anuncios.jsonl`: 2 avisos, ambos con ID de documento, URL de previsualización, título, expediente, procedimiento, categoría y descripción; ambos incluyen fecha de publicación documentada. Categorías: «Órganos de gobierno» (acta del pleno; 2026-11-25) y «Bandos» (campaña de matanza domiciliaria; 2026-11-05). La captura conserva las categorías y procedimientos originales y deja la clasificación como pendiente.
- Estado en `evidence/anuncios_state.json`: `complete=true`, `rows=2`, `clicks=0`. El tablero se presentó como un listado completo en una sola página. No se filtraron anuncios por tema.

## Otras páginas y cobertura

- La página municipal de [Publicaciones oficiales](https://www.galaroza.es/es/ayuntamiento/publicaciones-oficiales/) presenta un buscador por palabra, fechas y tipos (incluidos bandos, normativas, empleo, ordenanzas, licitación y plenos), pero la respuesta pública revisada solo expuso el formulario y no resultados ni enlaces públicos de documentos. La búsqueda GET sin filtros tampoco devolvió registros, y las rutas de categoría anunciadas por el selector respondieron HTTP 404. Se deja constancia de esta limitación; no se afirma que ese buscador archivístico esté cubierto por `complete=true`, que corresponde únicamente a la lectura completa del tablón Gestiona. Las publicaciones actuales expuestas en la sede se capturan desde el tablón oficial.
- La página oficial de [Urbanismo](https://www.galaroza.es/es/areas-tematicas/urbanismo/) describe servicios, y la página del [P.G.O.U.](https://www.galaroza.es/es/areas-tematicas/urbanismo/pgou/) enlaza un documento estático descrito como PGOU actualizado. No es un feed de expedientes ni de avisos de planeamiento. Por ello `proyectos.enabled=false`; el enlace queda documentado como referencia urbanística, sin fabricar registros de proyectos ni fechas.
- La [Sede Electrónica de la Diputación de Huelva](https://sede.diphuelva.es/opencms/sede/elements/secciones/index) y el [Tablón MOAD provincial](https://www.diphuelva.es/huelvasmart/contenidos/Tablon-de-Anuncios/) son servicios generales provinciales, no espejos dedicados al tablón de Galaroza. El BOP provincial y el perfil de contratación son fuentes distintas y quedan fuera de esta captura municipal.
- No se verificó un registro público fiable de licencias concedidas; `licencias.enabled=false`. `schedule.enabled=false` y `geocode.jitter_missing=false` según el alcance de este adaptador.

## Evidencia local

El JSONL y el estado de la captura en vivo se guardan bajo el directorio de
evidencia de este trabajo. No se guardan respuestas HTML de la sede, porque el
lector compartido conserva en cada registro las URLs oficiales verificables.
