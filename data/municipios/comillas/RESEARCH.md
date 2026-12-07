# Comillas — INE 39024

## Cobertura y fuentes oficiales

- Tablón oficial Gestiona: <https://comillas.sedelectronica.es/board/>. Captura
  mediante el lector compartido `municipio.gestiona_board`; el manifest activa
  `anuncios.enabled` y fija esta URL oficial.
- Sede electrónica y portada con resumen del tablón: <https://comillas.sedelectronica.es/info.0>.
  La portada ofrece «Más publicaciones» y el enlace lleva al tablón Gestiona.
- Web municipal: <https://www.aytocomillas.es/>.
- Documentos municipales de planeamiento: <https://www.aytocomillas.es/documentos/>.
  Publica enlaces al PGOU, modificaciones puntuales, criterios interpretativos,
  aprobación provisional del Plan Especial de Suelo Rústico, catálogo y PERI. Es
  una biblioteca de documentos; no expone un inventario completo y actualizado de
  expedientes/proyectos en curso. Por ello `proyectos.enabled: false`. Los avisos
  urbanísticos que aparezcan en el tablón general sí entran en la captura.
- BOC de Cantabria: <https://boc.cantabria.es/>. Es el boletín provincial general,
  no un espejo municipal dedicado. No se mezcla con la captura. Puede servir para
  localizar publicaciones oficiales que el ayuntamiento enlace desde sus avisos.
- Perfil del contratante enlazado desde la web municipal:
  <https://contrataciondelestado.es/wps/poc?uri=deeplink:perfilContratante&ubicacionOrganica=XyjU2VAsIhM%3D>.
  Es la plataforma de contratación independiente, no un tablón municipal ni un
  archivo dedicado; queda fuera del conjunto de anuncios.

La sede muestra un elemento de menú «Archivo», pero no se encontró desde la portada
ni el tablón un archivo histórico público dedicado a avisos municipales. La captura
cubre el listado público que expone el tablón Gestiona al momento de lectura. No se
filtra por tema, categoría ni fecha. No se encontró un espejo oficial dedicado
alojado por la diputación.

## Captura verificada

Captura en vivo: 2026-12-06. La lectura visitó `https://comillas.sedelectronica.es/board/`
y siguió una llamada Wicket «Más publicaciones» del mismo host. El componente de
paginación señaló fin de lista, sin bucle ni fallo. Resultado compartido:
14 avisos, 1 clic, `truncated: false`; `evidence/anuncios_state.json` registra
`complete: true`. Se guardaron la página inicial y la respuesta AJAX originales
en `evidence/comillas_board_page_01.html` y
`evidence/comillas_board_page_02.ajax.xml`, además del JSONL normalizado.

Los 14 avisos incluyen categoría original en los 14, procedimiento en los 14,
expediente en los 14, descripción en los 14, fecha de publicación en los 14 y
enlace oficial de documento en los 14. Las categorías presentes son «Anuncios»
(7), «Ordenanzas y reglamentos» (6) y «Presupuesto» (1). Fechas explícitas de
publicación: 2026-10-23 (2), 2026-11-09 (3), 2026-11-10 (1), 2026-11-13 (1),
2026-11-23 (3) y 2026-12-02 (4). Las fechas fin no estaban publicadas en las
filas capturadas y quedan vacías. La captura incluye, entre otros, padrones,
subvenciones, normativa y modificación presupuestaria; no se aplicó filtro de
urbanismo.

Los identificadores son los de Gestiona: hash estable del host de sede y del UUID
de documento. Cada registro conserva título, expediente, procedimiento, categoría,
descripción, fecha y URL de previsualización oficial cuando están disponibles.
El runner guardó `clase: pendiente` y no asignó clases editoriales.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_comillas` — 2 pruebas correctas.
- `municipio.anuncios_runner.update` en vivo, con `manifest._output_dir` apuntando
  a `evidence/` — `status: ok`, 14 filas, una página inicial más una página AJAX,
  `truncated: false`.
- Las pruebas verifican un aviso de empleo (no urbanismo), conservación de los
  metadatos fuente, fechas ISO y enlace absoluto, además de recorrer una segunda
  página con deduplicación del lector compartido.

`licencias.enabled`, `schedule.enabled` y `proyectos.enabled` permanecen en falso;
`geocode.jitter_missing` permanece en falso. No se generaron fechas ni geometrías.
