# Beniparrell — INE 46065

## Fuentes oficiales comprobadas

- Tablón oficial de la sede electrónica (Gestiona):
  <https://beniparrell.sedelectronica.es/board/>. Es la lista pública municipal
  de anuncios. El lector compartido conserva todas las categorías del catálogo
  y recorre el control «Mostrar más»; no aplica filtros de tema ni fecha.
- Inicio de la sede, con el bloque de tablón y las áreas del catálogo:
  <https://beniparrell.sedelectronica.es/info.0>. La portada muestra una selección
  reciente, no una lista independiente. La navegación visible incluye Secretaría,
  Contratación, Subvenciones, Archivo y Urbanismo y Vivienda, pero no se encontró
  un segundo tablón municipal ni un archivo histórico de anuncios separado.
- Réplica municipal en Diputación: no se encontró una copia del tablón en un
  portal de la Diputación de Valencia. El BOP es una publicación provincial
  general y queda fuera de esta captura. Enlaces útiles para edictos municipales
  publicados allí: <https://bop.dival.es/>.
- DOGV: publicación oficial autonómica general, no tablón municipal:
  <https://dogv.gva.es/>.
- Planeamiento: el inventario oficial estatal de planeamiento identifica para
  Beniparrell las Normas Subsidiarias de 1990:
  <https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf>.
  La Generalitat ofrece detalle municipal en
  <https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/341>, pero
  esa página agotó un intento HTTP de 20 segundos y no permitió verificar un
  listado de expedientes con documentos y metadatos. No se halló un feed fiable
  de proyectos municipal; por eso `proyectos.enabled` permanece `false`.

## Captura real y cobertura

El 2026-12-06 se ejecutó `municipio.anuncios_runner.update` con el manifest de
Beniparrell y `_output_dir` establecido en `evidence/`. La lectura terminó con
`status: ok`, 23 avisos, un clic de paginación, `truncated: false` y
`complete: true`. Se visitaron la página inicial del tablón y la respuesta
Wicket solicitada por «Mostrar más» (dos páginas/respuestas en total). Los
archivos resultantes están en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`.

Los 23 avisos conservan ID estable basado en sede y UUID de documento, URL
HTTPS de previsualización, título, expediente, descripción, procedimiento y
categoría original. La fuente acredita fecha de publicación para los 23 (rango
2010-10-15 a 2026-12-03); no acredita fecha de fin para ninguno. Categorías
originales: Ordenanzas y reglamentos (14), Empleo Público (6), Anuncios (3).
Las fechas se normalizan a ISO; el pipeline deja los 23 con clase `pendiente`.
Los enlaces de previsualización de cada documento constituyen los adjuntos
expuestos por el tablón. No se infirieron fechas adicionales ni se mezclaron
anuncios de los boletines generales.

El tablón respondió públicamente y se recorrió hasta ocultar el control de más
resultados. La cobertura se limita a lo que publica la sede en ese tablón; no
abarca edictos del BOP/DOGV que no estén también en el tablón municipal,
contratación en servicios independientes ni documentos no listados por la sede.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_beniparrell`
ejecutó 2 pruebas correctamente. Los fixtures cubren un aviso de empleo (no
urbanismo), conservación de los metadatos fuente, ISO y enlace absoluto, y la
unión paginada de avisos sin filtrado por categoría.
