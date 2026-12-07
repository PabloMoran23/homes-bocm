# Villanueva de la Reina — INE 23096

Verificación y captura local: 2026-12-06.

## Fuentes oficiales de anuncios

- Tablón vigente de la Sede Electrónica Gestiona: https://villanuevadelareina.sedelectronica.es/board/ — HTTP 200. Se usa el lector común `municipio.gestiona_board.read_board`, que procesa todas las páginas «Mostrar más» cuando existen. En esta lectura la página solo contenía una lista y no ofrecía paginación.
- Documentos municipales en exposición pública: https://vreina.smartown.es/gobierno-abierto/documentacion/ — HTTP 200. Página oficial enlazada desde el portal de transparencia municipal. Incluye documentos publicados de distintas materias y años; se incorporan todos los PDF enlazados, sin filtro temático. Es una página, sin paginación visible. Se deduplican enlaces repetidos al mismo PDF.
- Página principal municipal: https://vreina.smartown.es/ — confirma la sede electrónica y el portal municipal. La URL informativa antigua de sede `https://villanuevadelareina.sedelectronica.es/info.0` redirigió repetidamente en la petición directa; el tablón `/board/` sí es accesible y fue la fuente de captura.

El perfil municipal de contratación, https://vreina.smartown.es/ayuntamiento/perfil-del-contratante/, ofrece documentos estáticos antiguos y enlaza el servicio independiente de la Plataforma de Contratación del Sector Público. Se documenta como enlace útil, pero no se mezcla en el tablón: la plataforma de contratación es una fuente distinta y el perfil no está presentado como archivo de edictos. El BOP general de Jaén tampoco se incorpora; no se encontró un archivo de números dedicado exclusivamente al municipio.

## Captura y metadatos

La llamada real a `municipio.anuncios_runner.update` escribió evidencia en `evidence/` con `manifest._output_dir` apuntando allí. Resultado: **37 registros**, `truncated: false`, `complete: true`, cero clics de paginación. Son 7 avisos del tablón Gestiona y 30 documentos enlazados en exposición pública. Los IDs Gestiona se derivan de la sede y el ID del documento; los IDs del archivo municipal, de la URL estable del PDF. El lector une ambas fuentes y elimina enlaces duplicados.

El tablón conserva título, expediente, procedimiento, categoría original, descripción, fecha de publicación y enlace de vista del documento cuando los publica. En esta captura hay 7 fechas explícitas: 2025-01-09, 2026-05-27, 2026-11-18, 2026-11-25, 2026-11-29, 2026-12-01 y 2026-12-02. El archivo de exposición pública da título y URL de cada documento, pero no fecha, categoría o expediente en el índice; esos campos quedan vacíos, sin inferir fechas de nombres de archivo. Todos los registros están pendientes de clasificación por la canalización compartida.

La cobertura histórica del archivo se limita a los documentos que la página municipal expone actualmente (30 enlaces en la lectura); no se presenta como historial exhaustivo de anuncios retirados del tablón. No se hallaron páginas adicionales ni errores intermedios en los listados revisados. La sede puede retirar o sustituir avisos vigentes en lecturas futuras.

## Planeamiento y otros productos

No se verificó un inventario o feed municipal fiable de expedientes de planeamiento que permita producir una salida normal de proyectos. El portal ofrece actas y documentos sueltos, pero no un registro de proyectos; por eso `proyectos.enabled: false`. Las licencias y el calendario también permanecen desactivados. No se inventan ubicaciones ni fechas de proyecto.

## Validación

- `python -m unittest municipio.test_villanueva_de_la_reina`: 3 pruebas correctas con el intérprete `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.
- Incluye aviso no urbanístico, deduplicación del archivo y recorrido de dos páginas simuladas por el lector Gestiona compartido.
- Captura real: 37 registros, complete, con archivos `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
