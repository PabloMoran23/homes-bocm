# Rojales — INE 03113

Verificado el 2026-12-07 mediante lectura HTTP pública anónima. Captura en vivo
con `municipio.anuncios_runner.update`: 65 avisos, 3 peticiones «Mostrar más»,
65 publicaciones con sus metadatos visibles y `complete: true`. No se aplicaron
filtros por tema, categoría ni fecha. Evidencia local, incluidos los cuatro HTML
de la paginación, en `evidence/`.

## Tablón oficial y cobertura

- https://rojales.sedelectronica.es/board/ — HTTP 200, tablón oficial de Gestiona.
  El inicio municipal lo enlaza como «Tablón de Anuncios» y la sede también lo
  expone desde su menú «Publicidad». El lector compartido conserva las filas y
  sigue «Mostrar más» con la sesión/cookie Wicket: página inicial y 3 respuestas
  AJAX, 65 filas deduplicadas, sin bucles, fallos ni límite alcanzado.
- https://www.rojales.es/ — HTTP 200. Confirma los enlaces municipales al tablón,
  sede, transparencia, planeamiento y perfil de contratante.
- https://www.rojales.es/ayuntamiento/procesos-selectivos/ — espejo municipal
  temático de procesos de selección. Sus entradas enlazan anuncios de la sede;
  no es un segundo tablón general ni contiene avisos de todas las materias.
- https://contrataciondelestado.es/ — perfil de contratante enlazado desde la
  web municipal, servicio independiente de contratación; fuera de la captura del
  tablón según alcance.
- No se encontró una opción de archivo separada en el tablón público. La lista
  leída sí incluye publicaciones antiguas disponibles (la más antigua de las 65
  es 2017-05-03); no se afirmó que constituya un archivo histórico completo.
- No se añade el BOP de Alicante general: es un boletín provincial, no un espejo
  dedicado a Rojales. Los anuncios municipales del tablón que mencionan BOP se
  conservan como anuncios municipales, con su enlace de sede.

El listado no presentó avisos urbanísticos en esta lectura; se mantuvieron todos
los avisos no urbanísticos también. Categorías originales: Empleo Público 33,
Anuncios 25, Ayudas y Subvenciones 3, Bandos 3 y Órganos de gobierno 1. Los 65
registros tienen ID Gestiona derivado del host e ID documental, URL absoluta de
vista previa, título, fecha de publicación, expediente, procedimiento, categoría
y descripción. La sede no expuso fecha de fin en ninguna fila. Las fechas
publicadas abarcan 2017-05-03 a 2026-12-04; no se derivan fechas de documentos ni
del momento de captura. El listado da el documento mediante su URL `preview-document`;
no se observó un campo de adjuntos separado en las filas. Los registros nuevos
quedaron como `pendiente` para clasificación posterior.

## Planeamiento y proyectos

- https://rojales.sedelectronica.es/transparency/74369b7b-e478-4e7b-8d6d-3e479aceaed8/
  — HTTP 200, índice oficial de «Urbanismo, obras públicas y medio ambiente».
  Enumera 38 entradas de planeamiento urbanístico, 2 de modificaciones de
  planeamiento y 6 de proyectos de urbanización.
- Se intentó expandir públicamente las categorías de planeamiento, modificaciones
  y proyectos mediante las llamadas Wicket que la propia página expone. Las
  respuestas fueron HTTP 200 vacías, sin contenido de expedientes/documentos.
  El índice verifica que hay materiales, pero no ofrece en la lectura anónima
  confirmada un feed de proyectos que podamos recorrer íntegramente. Por ello
  `proyectos.enabled: false`; la cobertura de proyectos queda pendiente de una
  vía pública legible. No se fabrican expedientes, fechas ni geometrías.
- La web municipal también enlaza https://rojales.sedelectronica.es/transparency/
  como portal general de transparencia. La contratación independiente y el BOP
  provincial se registran como enlaces útiles, pero no como feeds del tablón.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_rojales` — 2 pruebas correctas. Comprueban un aviso
  no urbanístico con categoría/fecha/URL y la unión de filas entre dos páginas.
- Captura local de anuncios en `evidence/anuncios.jsonl` y
  `evidence/anuncios_state.json`: estado `complete: true`, 65 filas, 3 clics y
  `truncated: false`. Los cuatro HTML de origen están guardados en `evidence/`.
- `licencias.enabled: false`, `schedule.enabled: false` y
  `geocode.jitter_missing: false`.
