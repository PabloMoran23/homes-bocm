# La Vall de Boí — INE 25043

Verificación en vivo: 2026-12-06. La captura del tablón oficial devolvió 12
avisos y alcanzó el final de la lista publicada mediante una llamada «Veure'n
més» (1 página adicional, `truncated: false`). No se aplicaron filtros.

## Fuentes oficiales consultadas

- https://valldeboi.eadministracio.cat/board — Tauler d'anuncis de la sede
  electrónica municipal, plataforma identificada en su HTML como «espublico
  gestiona». HTTP 200 al solicitar `/board`; la ruta informativa `/info.0`
  redirigió repetidamente y no se usó. Tabla pública con las columnas Document,
  Expedient, Procediment, Categoria, Descripció y Data de Publicació. Incluye
  documentos mediante enlaces absolutos `/preview-document/<UUID>` y botón
  «Veure'n més» con paginación Wicket. El lector compartido conserva la etiqueta
  del documento, descripción, expediente, procedimiento, categoría, fecha e ID
  estable del documento.
- https://www.ajuntamentvalldeboi.cat/actualitat/avisos-pregons — sección
  municipal oficial y archivo RSS/Atom expuesto desde la propia página. HTTP 200;
  durante esta consulta indicó «Cap resultat en la cerca», por lo que no añadió
  registros. Feeds publicados por el portal:
  https://www.ajuntamentvalldeboi.cat/actualitat/avisos-pregons/avisos-pregons/RSS,
  https://www.ajuntamentvalldeboi.cat/actualitat/avisos-pregons/avisos-pregons/rss.xml
  y https://www.ajuntamentvalldeboi.cat/actualitat/avisos-pregons/avisos-pregons/atom.xml.
- https://www.ajuntamentvalldeboi.cat/tramits/tauler-electronic — enlace del
  Ayuntamiento al tablón electrónico, que apunta a la sede anterior.
- https://www.ajuntamentvalldeboi.cat/ajuntament/informacio-urbanistica —
  información municipal urbanística; enlaza visores y normativa, no un registro
  abierto de proyectos o expedientes urbanísticos. Por ello
  `proyectos.enabled: false` y se explica la cobertura limitada en el manifest.
  La plataforma general de contratación y el BOP provincial no se incorporaron:
  no son feeds municipales dedicados.

## Captura de anuncios

Ejecutada con `municipio.anuncios_runner.update` sobre el manifest municipal y
`manifest._output_dir = evidence/`. Resultado: `status: ok`, 12 registros, 1
clic de paginación, `complete: true`; evidencia local en `evidence/anuncios.jsonl`
y `evidence/anuncios_state.json`. Todos los registros se mantienen como
`pendiente` para clasificación posterior.

La tabla expuso fechas de publicación ISO entre 2026-09-17 y 2026-12-03. Las 12
filas incluyen expediente y procedimiento; todas llevan categoría fuente
`Anuncis` salvo una con `Ordenances i reglaments`. Entre lo capturado hay una
convocatoria del Jutjat de Pau, dos procesos selectivos, un proyecto de obra,
ordenanzas fiscales, información electoral y un convenio de vivienda protegida.
El texto de la publicación aparece en la columna Descripció y la columna
Document contiene la etiqueta visible del documento; no se sustituyeron fechas
ni se clasificaron por materia.

La sede muestra los avisos expuestos actualmente y no expone en la página
revisada una opción de archivo separado de anuncios caducados. La sección de
Avisos/Pregons del portal municipal sí ofrece RSS/Atom, pero el listado y los
feeds consultados estaban vacíos al capturar. La cobertura, por tanto, es la
lista completa visible del tablón y no un histórico de avisos ya retirados.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m
unittest municipio.test_la_vall_de_boi`: 2 pruebas correctas. Cubren la
conservación de un aviso de personal no urbanístico, fechas/expedientes y el
recorrido de paginación del lector Gestiona.
