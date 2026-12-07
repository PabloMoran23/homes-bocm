# Malpica de Tajo — fuentes y cobertura

## Anuncios oficiales

- Tablón municipal oficial, sede electrónica Gestiona: <https://malpicadetajo.sedelectronica.es/board/>.
- Página de inicio de la sede, que enlaza el tablón municipal: <https://malpicadetajo.sedelectronica.es/>.
- Se utiliza `municipio.gestiona_board.read_board` a través de `municipio.anuncios_runner.update`. La captura no filtra por tema, procedimiento, categoría ni fecha. Cada fila conserva el documento/URL de vista previa, título, expediente, procedimiento, categoría, descripción y fecha de publicación si la fuente la muestra. Los identificadores son hashes estables del host y UUID del documento.
- El tablón público devuelve un listado de avisos expuestos, no un archivo histórico. En la inspección no aparecieron enlaces de archivo ni controles de paginación en el HTML actual. Captura en vivo del **2026-12-06**: 1 página inicial, 0 clics AJAX, 5 avisos, estado del lector `complete: true` y `truncated: false`. El listado no ofrecía otra página o lista archivada.
- Metadatos de la captura: fechas de publicación explícitas del **2026-11-13 al 2026-11-25**; 2 avisos de `Empleo Público` y 3 de `Ordenanzas y reglamentos`. Las cinco filas incluyen título, expediente (`593/2026`, `578/2026`, `495/2026`, `472/2026`, `467/2026`), procedimiento, categoría, descripción y enlace de vista previa del documento. No se muestran fechas de fin ni enlaces de adjuntos separados en las filas. La captura JSONL y el estado local se guardan bajo `evidence/`.
- El BOP de Toledo es un boletín provincial general, separado del tablón municipal; no se incorpora como otro feed. Sus avisos municipales, cuando correspondan, son útiles como publicación oficial complementaria: <https://bop.diputoledo.es/>. No se halló un archivo de números de una gaceta municipal dedicada a Malpica.

## Planeamiento y proyectos

- No se verificó un feed municipal oficial de expedientes o proyectos de planeamiento que permita capturar un inventario fiable. La documentación normativa publicada en DOCM y los edictos puntuales del BOP no proporcionan ese feed municipal; por ello `proyectos.enabled: false`.
- La Junta publica normas y expedientes territoriales en DOCM, incluida documentación de Malpica, pero es una fuente normativa autonómica, no un inventario municipal de proyectos: <https://docm.jccm.es/docm/>.
- `licencias.enabled: false`; no se verificó un registro público de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Captura de referencia

La captura de esta ejecución está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, generada en vivo por `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Un fallo de lectura, una fuente inaccesible o controles/páginas sin recorrer implicarían cobertura parcial/bloqueada; no se presume completo un tablón vacío.
