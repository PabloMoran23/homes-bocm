# Fornelos de Montes: investigación de fuentes

## Tablón municipal

- Fuente principal: [tablón oficial de la sede electrónica](https://fornelos.sedelectronica.gal/board/).
- La portada oficial [de la sede](https://fornelos.sedelectronica.gal/info.0) enlaza al mismo tablón. Sus documentos incluyen convocatorias, presupuesto, anuncios generales y otras categorías; no se aplican filtros temáticos ni de fecha.
- Plataforma Gestiona/esPublico. El manifest fija `anuncios.enabled: true` y la URL oficial del tablón; la captura usa `municipio.gestiona_board.read_board`.
- Lectura en vivo del 2026-12-06: GET inicial más 1 respuesta Wicket de «Máis publicacións», 13 filas únicas, `truncated: false`, `complete: true`. No se mostró otro paginador ni archivo histórico en el tablón. El lector conserva ID, URL de documento, título, expediente, procedimiento, categoría, descripción y fecha explícita de publicación. Las 13 filas tienen ID único; 13 quedan en clasificación pendiente.
- Categorías originales: `Anuncios` (8), `Orzamento` (4) y `Órganos de goberno` (1). Fechas de publicación observadas: 2025-01-16 y de 2026-10-26 a 2026-12-04; nueve fechas distintas. No se asignaron fechas de fin cuando no aparecen en la fuente.
- La web municipal también tiene páginas [Anuncios en gallego](https://fornelos.gal/anuncios/) y [Anuncios en castellano](https://fornelos.gal/es/anuncios_c/). Se guardaron ambas en evidencia. Son páginas únicas de contenido estático, sin fechas de publicación, filas de documentos ni paginación; la sección «Taboeiro de anuncios» que contienen es una recopilación de textos informativos sobre subvenciones/actuaciones municipales, no un archivo identificable de anuncios de la sede. La web enlaza la sede como canal de «Tramitación en liña». Por estas señales no se tratan como una segunda lista oficial del tablón. Son útiles como contexto, pero no se mezclan fragmentos sin fecha de esa página de información con registros documentales del tablón.
- La sede muestra además un enlace independiente al [perfil de contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&idBp=oq%2BALcBT7Ek%3D). Es un servicio de contratación general, no el tablón municipal ni un archivo del tablón, y queda fuera de esta captura. El BOPPO general también queda fuera; sí se capturan los documentos municipales que aparecen en el tablón.

## Planeamiento

- Fuente oficial: [Inventario municipal SIOTUGA de la Xunta de Galicia](https://siotuga.xunta.gal/siotuga/inventario?lang=es_ES&codine=36019). Su [ayuda oficial](https://siotuga.xunta.gal/siotuga/axuda?lang=es_ES) explica el inventario por municipio; el formulario permite consultas directas por INE y la web expone consultas JSON para planeamiento general, de desarrollo e histórico.
- La consulta en vivo devolvió un instrumento de planeamiento general: Plan Xeral de Ordenación Municipal, documento SIOTUGA 22830. Fechas acreditadas: aprobación 2003-06-27, BOP 2003-09-23, DOG 2003-09-12 y normativa BOP 2003-09-23. Las secciones de desarrollo e histórico devolvieron `null` (sin filas). Se habilita `proyectos` para refrescar este inventario oficial. La respuesta consultada no aporta geometría.
- No se verificó un registro público municipal de licencias concedidas; `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Evidencia local y comprobaciones

- `evidence/gestiona-board-page-1.html` y `evidence/gestiona-board-page-2-wicket.xml`: páginas/respuestas públicas originales consultadas.
- `evidence/gestiona-board-capture.json`, `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/anuncios-runner-result.json`: lectura del lector y captura local del pipeline.
- `evidence/municipal-anuncios-gl.html`, `evidence/municipal-anuncios-es.html`: páginas municipales paralelas revisadas.
- `evidence/siotuga-inventario.html` y `evidence/siotuga-{general,desarrollo,historico}.json`: consultas oficiales del inventario de planeamiento.
- Captura ejecutada con `MunicipioManifest._output_dir = evidence/`: 13 filas, 1 clic, `complete: true`.
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fornelos_de_montes` (2 pruebas, OK). Incluyen una publicación no urbanística y paginación de varias páginas.
