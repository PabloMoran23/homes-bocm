# Casarabonela — INE 29040

Investigación y captura en vivo: 2026-12-06.

## Fuentes oficiales de anuncios

- Tablón electrónico de la sede municipal Gestiona: <https://casarabonela.sedelectronica.es/board/> — HTTP 200. La portada oficial enlaza el mismo Tablón de anuncios: <https://casarabonela.sedelectronica.es/info.0>.
- Se utilizó el lector compartido `municipio.gestiona_board.read_board`; el manifest activa `anuncios.enabled: true` y fija la URL oficial. Se recorrió la página inicial y se pulsó una vez el control Wicket «Mostrar más» de la sesión. Resultado: 18 avisos, `clicks: 1`, `truncated: false`, `complete: true`. No hay filtro por materia, categoría o fecha.
- La navegación revisada no ofrece enlace a un archivo histórico ni a un segundo tablón municipal. El tablero inspeccionado muestra los anuncios publicados/en exposición; la captura no afirma recuperar publicaciones retiradas que no aparezcan en esta vista. No se halló una gaceta municipal separada ni un espejo oficial dedicado a Casarabonela alojado por la Diputación.
- El BOPMA general y el tablón edictal general de la Diputación no se integran como feeds municipales: no se verificó en ellos un tablero o archivo de ediciones dedicado a Casarabonela. BOJA y contratación estatal son publicaciones/servicios generales separados. Como referencia útil de planeamiento oficial (no como feed municipal exhaustivo), el BOJA publicó el PGOU de Casarabonela en <https://www.juntadeandalucia.es/boja/2026/124/31> el 2026-06-30.

## Resultado y metadatos

La ejecución solicitada de `municipio.anuncios_runner.update` escribió evidencia en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; se preservó también la respuesta HTML inicial en `evidence/board-initial.html`.

- 18 avisos devueltos; 18/18 tienen título, URL oficial de previsualización, expediente, descripción y categoría original (`Anuncios`). Los ID son estables `gestiona-…`, derivados por el lector del host oficial y el UUID del documento.
- 18/18 tienen fecha de publicación explícita; fechas observadas: 2018-09-26 a 2026-12-04. El tablón no publicó fecha de fin para estos registros.
- Procedimiento original: `Procedimiento Genérico` (17) y `Alta en Servicio Público` (1). Todos quedaron `clase: pendiente`; no se asignaron clases editoriales.
- Las URL de previsualización enlazan el documento oficial. El listado no expone enlaces de adjuntos independientes.

La cobertura obtenida es completa para el listado que el tablón sirvió en esta lectura. No se comprobó acceso a publicaciones expiradas ni se descubrió un archivo histórico público; no se presenta la captura como histórico integral del municipio.

## Planeamiento y otras salidas

No se verificó un feed municipal estructurado de proyectos/planeamiento con inventario actualizable y semántica documental consistente. Hay publicaciones oficiales sueltas del PGOU en BOJA, pero no constituyen un feed municipal exhaustivo; por eso `proyectos.enabled: false`. Los anuncios urbanísticos que aparezcan en el tablón sí se capturan con el resto de avisos. `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_casarabonela`: 2 pruebas correctas. Cubren un aviso de empleo no urbanístico, preservación de categoría/procedimiento/fecha/URL y lectura de una segunda página mediante «Mostrar más».
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 18 avisos, 1 clic, sin truncamiento.
