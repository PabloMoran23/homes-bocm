# Cheste: investigación de anuncios y planeamiento

## Fuentes oficiales verificadas

- Tablón oficial de la Sede Electrónica de Cheste (Gestiona): https://cheste.sedelectronica.es/board/
- Inicio de la Sede, con acceso al tablón y avisos recientes: https://cheste.sedelectronica.es/info.0
- La sede es una fuente dedicada exclusivamente a Cheste. El tablero incluye empleo público, subvenciones, anuncios, licencias y otras categorías; no se filtra por tema.
- Los enlaces de menú «Archivo» y «Urbanismo y Vivienda» abren las fichas/catálogos de procedimientos (`/dossier.1` y `/dossier.2`), no un archivo de avisos ni una relación de proyectos.
- El Boletín Oficial de la Provincia de Valencia es un boletín general provincial, y la Plataforma de Contratación del Sector Público es un servicio independiente. No forman parte de esta captura municipal. Son referencias útiles cuando se necesita consultar anuncios que Cheste publique además en esos servicios.

## Método y cobertura

Se utiliza `municipio.gestiona_board.read_board`, que conserva todas las filas visibles, los datos de las celdas, las referencias a documento, el expediente, procedimiento, categoría, descripción y fechas expresamente publicadas. El lector pagina mediante «Mostrar más» con la sesión/cookie Wicket y deduplica por ID estable asociado al host y al UUID del documento. Los avisos nuevos quedan pendientes de clasificación.

El tablón consultado es el listado oficial de avisos en exposición. No se encontró un archivo histórico de avisos público separado: la opción de navegación «Archivo» es un catálogo de trámites. No se añadió el BOP provincial general ni el perfil de contratante a esta captura.

No se verificó un inventario municipal independiente y fiable de expedientes de planeamiento o proyectos. La sede tiene el catálogo «Urbanismo y Vivienda» y el tablón puede publicar anuncios urbanísticos; ninguno de ellos es un inventario de proyectos. Por ello `proyectos.enabled=false`. Los avisos urbanísticos que aparezcan en el tablón sí se capturan en anuncios. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Captura de evidencia

Captura local requerida: `municipio.anuncios_runner.update`, 2026-12-07 UTC. Resultado `ok`, `complete=true`, 17 avisos únicos en 2 páginas (1 clic «Mostrar más»), sin páginas fallidas ni límite alcanzado. El HTML original de ambas respuestas se guardó en `evidence/source-pages/001.html` y `002.html`; las URLs visitadas están en `evidence/source-pages/visited_urls.txt`, y las filas normalizadas y estado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Metadatos observados: 17/17 avisos tienen título, expediente, procedimiento, categoría, descripción, UUID de documento y fecha de publicación documentada; ninguno publica fecha de fin. Categorías originales: «Anuncios» 12, «Empleo Público» 4 y «Ayudas y Subvenciones» 1. Las fechas publicadas abarcan 2026-04-20 a 2026-12-04. No se asignaron fechas no presentes en el listado.

Límite de cobertura: se leyó completa la lista pública de avisos en exposición, pero esta fuente no presenta un archivo histórico de anuncios separado. No se buscaron expedientes cerrados fuera de ese tablón. El listado de la sede enlaza anuncios de categorías distintas, así que los 17 registros se conservaron sin filtro temático. Los tablones de BOP general y contratación independiente quedan fuera del alcance municipal definido.
