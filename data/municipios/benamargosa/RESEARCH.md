# Benamargosa — investigación municipal

## Tablón y cobertura de anuncios

- Tablón oficial municipal: <https://benamargosa.sedelectronica.es/board/>.
- Sede electrónica y página de inicio: <https://benamargosa.sedelectronica.es/info.0>.
- Plataforma: Gestiona (`*.sedelectronica.es`); se usa `municipio.gestiona_board.read_board` a través del paso compartido `anuncios_runner.update`.
- La página del tablón mostraba “Mostrando: Todos”; el cuadro de búsqueda estaba vacío y la carga completa recuperó **43 anuncios** en **4 llamadas “Mostrar más”** (página inicial más cuatro respuestas AJAX). El lector devolvió `truncated=false`.
- Categorías originales: 32 “Ordenanzas y reglamentos”, 7 “Anuncios”, 3 “Empleo Público” y 1 “Bandos”. No se filtra ninguna de ellas.
- Los 43 registros incluyen fecha explícita de publicación (rango **2013-07-26 a 2026-12-03**), título, expediente, procedimiento, categoría y descripción. Cada registro enlaza a su vista previa del documento; no había enlaces de adjuntos separados en las filas. No se infieren fechas de fin.
- Se conservan todos los registros devueltos sin filtrar por materia, categoría ni fecha. Entre ellos hay empleo y avisos administrativos/no urbanísticos, además de publicaciones de otras categorías.
- Se revisaron las rutas y enlaces públicos de la página: no se expone un archivo histórico independiente ni otra lista municipal de anuncios. El enlace “Tablón de anuncios” vuelve a `/board`; el selector está en “Todos”. Los enlaces de documentos apuntan a la vista previa oficial de la misma sede. No se halló un espejo oficial dedicado adicional. No se captura el BOP de Málaga general ni la plataforma de contratación como si fueran el tablón municipal.
- La sede contiene un servicio de Perfil del contratante, pero no es un tablón municipal de avisos separado; los servicios de contratación externos quedan fuera del alcance de este feed.

## Planeamiento y otros feeds

- No se activa `proyectos`: no se encontró un inventario municipal completo y vigente de proyectos de urbanismo. Un documento municipal de contratación menciona un Proyecto de Delimitación de Suelo Urbano aprobado el 2022-12-14 y publicado en BOP el 2022-12-21; la delimitación no equivale por sí misma a un feed de proyectos urbanísticos.
- Referencias consultadas sobre la delimitación: [sumario del BOP de Málaga de 2022-12-29](https://www.bopmalaga.es/sumario.php?fecha=29-12-2022) y [documentación municipal en la Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/wps/wcm/connect/PLACE_es/Site/area/docAccCmpnt?DocumentIdParam=2025-6ad599b5-6239-443f-a309-ab29875d73f6&cmpntname=GetDocumentsById&source=library&srv=cmpnt#page=2). Estos son enlaces de referencia del antecedente urbanístico, no fuentes de anuncios capturadas.
- La Junta mantiene SITUA/SITU@ y VITUA para consultar instrumentos vigentes y en tramitación: <https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html>. La propia Junta advierte que los datos de SITU@ están en proceso de carga, revisión y depuración, no están completos y no sustituyen al Registro Autonómico. Por ello no se usa como feed de captura completo para Benamargosa.
- `licencias.enabled=false`: no se verificó un registro público de licencias concedidas. `schedule.enabled=false` y `geocode.jitter_missing=false` según el alcance solicitado.

## Captura de verificación

Captura local a través de `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- `evidence/anuncios.jsonl`: 43 filas; cada una queda marcada `clase: pendiente` por el pipeline compartido.
- `evidence/anuncios_state.json`: `complete: true`, `clicks: 4`, `rows: 43`.
- Feeds consultados: un único tablón municipal oficial Gestiona. No se consultaron feeds provinciales generales ni servicios externos de contratación.
