# Puebla de Don Rodrigo: fuentes oficiales y captura

## Fuentes verificadas

- Tablón oficial de la sede electrónica (Gestiona): https://puebladedonrodrigo.sedelectronica.es/board/
- La página municipal de sede electrónica confirma que el eTablón publica los edictos, anuncios y convocatorias municipales y de otras administraciones, permite descargar los PDF y es de acceso libre: https://puebladedonrodrigo.es/sede-electronica/
- La portada oficial de la sede expone publicaciones recientes y un control «Más publicaciones»; es la misma sede y no un archivo independiente: https://puebladedonrodrigo.sedelectronica.es/
- Normativa municipal publicada como documentación de referencia: https://puebladedonrodrigo.es/normativa-municipal/ . Esta página es un catálogo de ordenanzas, no un archivo cronológico del tablón, por lo que no se incorpora como anuncios adicionales.

El manifest dirige el lector compartido Gestiona al tablón oficial. El lector conserva todos los anuncios de todas las categorías y recorre las páginas mediante «Mostrar más». No se incluyen el BOP provincial general ni el servicio independiente de contratación; no se encontró un espejo municipal dedicado en esas fuentes.

## Planeamiento y proyectos

La sede muestra la categoría temática «Urbanismo y Vivienda», pero no se verificó un feed municipal público o un inventario de actuaciones de planeamiento. La página de normativa solo enlaza ordenanzas, no aporta un inventario de proyectos. Por ello `proyectos.enabled` permanece en `false`; no se generan proyectos inferidos desde anuncios. Licencias y calendario también permanecen desactivados.

## Captura en vivo

Captura ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Resultados y evidencia de los registros preservados en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Feed leído: tablón Gestiona oficial indicado arriba.
- Páginas visitadas: 1 (`/board/`), 0 clics de paginación; la tabla no presenta control de páginas adicionales y el selector indica «Mostrando: Todos».
- Anuncios capturados: 5; estado `complete: true`, `truncated: false`.
- Fechas de publicación documentadas: 2026-10-07 a 2026-11-30. Ninguno de los registros capturados documenta fecha de fin.
- Metadatos disponibles en los registros: título, URL oficial de preview, UUID de documento, expediente, procedimiento, categoría, descripción y fecha de publicación. La categoría se conserva tal como figura en la sede (cuatro «Anuncios», uno «Empleo Público»); los procedimientos también se guardan literalmente.
- No se identificó un archivo histórico público separado dentro del tablón. El eTablón consultado es el listado oficial público verificado; el sitio municipal enlaza a este eTablón y su portada no constituye un archivo municipal distinto.
- Cobertura de la lectura actual completa según la respuesta del tablón. La lista Gestiona muestra avisos publicados y no se ha verificado un archivo histórico para anuncios retirados; no se afirma cobertura histórica de avisos ya retirados.

