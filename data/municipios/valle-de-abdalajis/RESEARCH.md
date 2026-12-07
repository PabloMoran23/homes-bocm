# Valle de Abdalajís: fuentes y captura

## Tablón municipal

- Fuente principal: [tablón oficial de la sede electrónica](https://valledeabdalajis.sedelectronica.es/board/), una sede Gestiona. Se configura `anuncios.enabled: true` y se usa el lector compartido `municipio.gestiona_board`; el lector mantiene todas las categorías y no aplica filtros temáticos ni temporales.
- La captura en vivo del 2026-12-06 devolvió 6 anuncios en 1 página, con 0 clics de paginación y `truncated: false`. La página presenta el selector «Mostrando: Todos» y no expone un control para cargar más páginas ni un enlace de archivo histórico. Por ello, la cobertura verificada es el tablón público que la sede expone en esta consulta; no se presume acceso a avisos retirados.
- Metadatos de los 6 registros: título/documento, expediente, procedimiento, categoría, descripción, URL de vista previa y fecha de publicación estaban presentes. Fechas observadas: 2026-10-20, 2026-11-05, 2026-11-17, 2026-11-25, 2026-11-26 y 2026-12-03. Categorías: Empleo Público (1), Presupuesto (4) y Urbanismo (1). Se conserva la categoría/procedimiento publicados y el pipeline mantiene todos como `pendiente`.
- Comprobación de fuente anterior: el tablón de la sede de Diputación citado en documentación municipal anterior, [sede.malaga.es/valledeabdalajis/](https://sede.malaga.es/valledeabdalajis/), redirige a `https://sede.malaga.es/cambiosede.html` y devuelve HTTP 404 sin contenido. No se usa como feed vigente ni se encontró allí un archivo accesible. La página municipal [valledeabdalajis.es](https://www.valledeabdalajis.es/) respondió HTTP 202 sin cuerpo en la consulta directa; no ofreció una lista alternativa verificable.
- No se añade el BOPMA general ni una plataforma de contratación separada: no son tablones municipales dedicados. Sus enlaces se pueden consultar desde las publicaciones fuente cuando corresponda.

## Planeamiento municipal

- Fuente de proyectos independiente del tablón: [portal PBOM de Valle de Abdalajís en IDEMAP](https://idemap.es/pbom/php/municipio/municipio.php?cod_mun=29093), alojado en la Diputación Provincial de Málaga. El portal público identifica el Plan Básico de Ordenación Municipal y reúne fases, participación y documentación; se conserva como proyecto, sin atribuirle fechas no publicadas.
- La página consultada identifica como fase actual «1. PARTICIPACIÓN CIUDADANA» y contiene 4 PDF de participación (Tríptico Informativo, Guía de Participación, Plan de Participación y Encuesta de Participación). La sección de documentos del PBOM indica que aún no hay documentos publicados. La ficha de proyecto conserva la fase, descripción y adjuntos que expone la fuente; no se asigna fecha ni estado de aprobación.
- No se habilitan licencias ni calendario. No se halló un feed fiable de licencias concedidas o agenda de sesiones en las fuentes consultadas. `geocode.jitter_missing` permanece en `false`.

## Evidencia y validación

- Evidencia local guardada en `evidence/board-source.html`, `evidence/pbom-source.html`, `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/proyectos.jsonl`. El estado de la captura registra `rows: 6`, `clicks: 0` y `complete: true`.
- La prueba en vivo se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`; resultado: `status: ok`, 6 filas, `truncated: false`, 6 `pendiente`.
- `python -m unittest municipio.test_valle_de_abdalajis`: 3 pruebas correctas. Cubren una publicación ajena a urbanismo, la paginación del lector compartido y el parser del portal de planeamiento.
