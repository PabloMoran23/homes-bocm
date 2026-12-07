# Covaleda: investigación de anuncios y fuentes municipales

## Captura oficial de anuncios

- Tablón municipal verificado: [https://covaleda.sedelectronica.es/board/](https://covaleda.sedelectronica.es/board/), sede oficial Gestiona. La web municipal enlaza a su sede y el propio BOP de Soria identifica este tablón como el del Ayuntamiento.
- Lector: `municipio.gestiona_board.read_board`, compartido. Se configuró `anuncios.enabled: true` y `anuncios.board_url` con la URL oficial.
- Captura local ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`. Resultado: 56 anuncios, 2 clics AJAX “Mostrar más” (3 páginas de listado en total), `truncated: false`, `complete: true`. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Fechas de publicación expresas: 2012-02-24 a 2026-12-04; los 56 registros capturados ofrecieron fecha. El lector conserva los campos publicados: título, URL de previsualización, identificador de documento, expediente, descripción, procedimiento y categoría. Las categorías vistas incluyen Ordenanzas y reglamentos, Anuncios, Empleo Público, Urbanismo, Ayudas y Subvenciones y Bandos. Los documentos se enlazan mediante la URL oficial `preview-document`.
- Se capturan avisos de todas las materias y se dejan como `pendiente` para clasificación posterior. No hay un archivo histórico separado del tablón visible verificado. El tablero ofrece su lista pública y paginación AJAX; los 56 anuncios de esa lista se leyeron hasta el final.

## Fuentes adicionales y límites

- [Web municipal, Ayuntamiento](https://covaleda.es/ayuntamiento/) enlaza la sede, el [BOP de Soria](https://bop.dipsoria.es/) y otros boletines oficiales. El [BOPSO](https://bop.dipsoria.es/) es un boletín provincial general, no un espejo municipal dedicado ni un archivo de ediciones municipales; por ello queda fuera de esta captura. Se proporciona como enlace útil, sin considerar incompleto el tablón por no ingerir el BOP general. La contratación también enlazada desde la web es la plataforma general PLACSP y queda fuera de alcance.
- La página municipal de [Ordenanzas](https://covaleda.es/ordenanzas/) publica documentos normativos municipales descargables. Es una biblioteca de normas y no un segundo listado de anuncios o exposiciones. Puede servir para consultar normativa; los anuncios de aprobación/exposición que constan en el tablón sí se capturan allí.
- Se revisaron la portada municipal/entrada de Ayuntamiento, la página de ordenanzas y el tablón de la sede. No se encontró una página pública separada de avisos/exposiciones ni un archivo municipal dedicado adicional al tablón Gestiona.
- No se verificó un feed municipal fiable de planeamiento/proyectos con registros y documentos vigentes. La biblioteca de ordenanzas no equivale a un inventario de planeamiento; por eso `proyectos.enabled: false`. Los anuncios urbanísticos publicados en el tablón están incluidos en la captura general.
- No se verificó un registro público de licencias concedidas: `licencias.enabled: false`. `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_covaleda` con el intérprete local indicado: 2 pruebas correctas. Cubren un bando no urbanístico, conservación de categoría/procedimiento/fecha y paginación multipágina del lector Gestiona.
