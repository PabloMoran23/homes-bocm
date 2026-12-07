# Puigverd de Lleida: fuentes y captura

## Anuncios municipales

La captura une dos fuentes municipales oficiales:

1. **Tauler d'anuncis de la seu Gestiona**: <https://puigverdlleida.eadministracio.cat/board/>. La web municipal identifica el [Tauler Electrònic](https://www.puigverdlleida.cat/serveis/administracio-electronica/tauler-electronic) y lo enlaza al servicio e-TAULER. La sede Gestiona expone además un tablón vigente propio.
2. **e-TAULER del Ajuntament de Puigverd de Lleida**, alojado por el Consorci AOC: <https://tauler.seu-e.cat/inici?idEns=2518260009>. El sitio oficial del ayuntamiento lo enlaza directamente. `amagarHistoric=false` en la ficha pública del organismo; su API expone el archivo histórico junto con los anuncios vigentes. Se recorrieron todas las páginas declaradas por la API y los detalles públicos de cada aviso.

El [portal de transparencia de la Seu-e](https://seu-e.cat/ca/web/puigverddelleida) también presenta una sección «Tauler d'edictes i anuncis», pero no se identificó un tercer inventario independiente de publicaciones: los enlaces municipales comprobados llevan a los dos tablones anteriores. El RSS del e-TAULER expone una selección vigente; se usó la lista API paginada, que incluye también esos registros y el archivo, no una captura RSS aparte.

La captura se ejecutó el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`:

- Gestiona: una página inicial consultada, **4 avisos**; fechas **2026-03-18–2026-11-27**. Los cuatro conservaron título, categoría y descripción; no publicaban adjuntos en las filas del tablón.
- e-TAULER: páginas **0–13** (14 páginas, 10 avisos por página salvo la última), **139 avisos** (9 marcados `ACTIU`, 130 `HISTORIC`), más 139 consultas de detalle para conservar metadatos de documentos. Todos incluyen fecha de publicación, descripción y clasificación original; el rango publicado es **2018-12-12–2025-12-03**. Los detalles exponen enlaces de adjuntos para los 139 avisos.
- Unión capturada: **143 avisos**, 143 IDs únicos; todos tienen fecha, título y página oficial de origen. Se conserva `fuente_original` (`gestiona` o `etauler`), la URL de la publicación, la categoría o clasificación original y los enlaces de adjuntos disponibles. La captura del pipeline dejó `clase: pendiente` para todos.
- `anuncios_state.json`: `complete: true`, `truncated: false`, 14 solicitudes de lista/paginación de e-TAULER. No hubo páginas fallidas ni límite alcanzado. El archivo público más antiguo observado empieza el 2018-12-12; la cobertura histórica se limita a lo que expone la sede.

La prueba contiene publicaciones no urbanísticas, por ejemplo «Bases de Convocatòria - SELECCIÓ PERSONAL TEMPORAL» (2025-12-03). No se filtra por tema, categoría ni fecha. No se incorpora el BOP de Lleida general ni el perfil de contratación independiente: son servicios provinciales/de contratación distintos, no tablones municipales adicionales.

## Planeamiento y proyectos

El ayuntamiento enlaza desde [Informació Urbanística](https://www.puigverdlleida.cat/ajuntament/informacio-urbanistica) su visor y la normativa urbanística de la Generalitat. El [Registre de planejament urbanístic de Catalunya (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/) confirma que permite consultar los instrumentos vigentes de los municipios. Se usa su buscador público por código municipal **25182**, se leen las 14 filas declaradas y se conservan las ocho que el propio registro atribuye a Puigverd de Lleida y marca como vigentes. Las demás filas son planes compartidos atribuidos a otros municipios o expedientes municipales no vigentes. Cada detalle aporta expediente, fechas de aprobación/publicación y documentos disponibles.

La captura de proyectos guardada en `evidence/proyectos.jsonl` contiene **8 registros vigentes**, fechas de publicación **1992-02-03–2015-02-24**, ocho fechas de aprobación y **48 enlaces documentales**. Incluye las Normes subsidiàries y modificaciones, además de planes especiales. No se inventan coordenadas ni geometría; `publication_ready` queda en `false`.

No se habilitaron licencias ni calendario: no se verificó un registro público fiable de licencias concedidas o una fuente oficial de sesiones que deba capturarse en estos feeds.

## Pruebas y evidencia

- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: captura local completa.
- `evidence/proyectos.jsonl`: salida local del lector del RPUC.
- Ejecutado con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_puigverd_de_lleida` (**3 pruebas, OK**). Se prueba el recorrido de varias páginas, un aviso de empleo no urbanístico, preservación de fechas/clasificaciones/adjuntos y normalización de un plan RPUC.
