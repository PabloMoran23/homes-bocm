# Casares: fuentes municipales

## Tablón y boletines

- Tablón oficial de la sede electrónica (Gestiona): <https://casares.sedelectronica.es/board/>. Inicio con información del tablón: <https://casares.sedelectronica.es/info.0>.
- El tablón mostrado en la portada ofrece «Más publicaciones»; se verificó la carga adicional Wicket del listado. El lector compartido Gestiona recorrió la página inicial y una página adicional («Mostrar más»), y terminó sin truncamiento ni error. En la lectura del 2026-12-07 capturó 18 avisos, todos con fecha de publicación documentada (2024-12-20 a 2026-12-04). Campos presentes: título, descripción, expediente, procedimiento, categoría original, fecha y URL oficial del documento. Categorías: Anuncios (8), Empleo Público (6), Órganos de gobierno (2), Ayudas y Subvenciones (1), Ordenanzas y reglamentos (1). Incluye temas diversos, entre ellos empleo, elecciones, subvenciones, ordenanzas y anuncios municipales.
- No se identificó un archivo histórico separado del tablón en la sede; la lectura cubre los anuncios que el tablón público devuelve mediante «Más publicaciones». La sede enlaza aparte al Perfil del Contratante/Plataforma de Contratación del Estado y a la Sede Electrónica PRP Málaga; son servicios separados y no se incorporan como si fueran anuncios del tablón municipal. El BOP general de Málaga también queda fuera del alcance. Un documento municipal que se publique en el tablón sí se captura allí.
- Evidencia del capture: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` (estado complete, 18 filas, un clic de paginación).

## Planeamiento y otros flujos

- La sede incluye anuncios urbanísticos que aparezcan en su tablón y estos quedan dentro de la captura general.
- El Ayuntamiento ha publicado información/noticias del avance PGOM, por ejemplo <https://www.casares.es/2025/04/08/casares-avanza-en-su-plan-general-de-ordenacion-municipal/> y la categoría <https://www.casares.es/category/urbanismo/>. La investigación no verificó un inventario oficial descargable y mantenido de expedientes de planeamiento; noticias informativas no bastan como feed fiable. Por ello `proyectos.enabled=false` y la cobertura de proyectos no está habilitada.
- No se verificó un registro público fiable de licencias concedidas (`licencias.enabled=false`). No se ha habilitado agenda/schedule. No hay coordenadas inferidas ni jitter.

## Validación

- `python -m unittest municipio.test_casares`: 2 tests, OK. Prueba conservación de un aviso de empleo (no urbanismo), fecha/categoría/enlace y paginación con dos páginas simuladas.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 18 avisos, `clicks=1`, `truncated=false`.
