# Teverga: fuentes y cobertura

## Tablones oficiales

- [Tablón electrónico actual](https://teverga.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx): lista «Anuncios publicados» de la sede municipal Sedipualba. En la captura del 2026-12-06 devolvió 12 avisos. Se visitó la lista y las 12 fichas de anuncio (13 páginas). La sede también ofrece [RSS](https://teverga.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx); se comprobó que publica el mismo conjunto actual y no aporta un archivo adicional.
- [Tablón histórico de la sede anterior](https://teverga.sede.e-ayuntamiento.es/informacionpublica/infopublica): la propia página lo identifica como acceso a la información anterior al 2026-08-27. Se capturaron sus 304 filas de «01. Nuestro Ayuntamiento» y se visitaron las 304 fichas (305 páginas). Las tablas separadas de Principado, Administración Estatal, juzgados, tráfico y otras administraciones no son anuncios municipales y se excluyeron.
- La página municipal de [documentos sometidos a información pública](https://www.aytoteverga.org/documentos-sometidos-a-informacion-publica) remite al tablón; no se encontró un listado municipal paralelo. La portada municipal enlaza además la plataforma de contratación, que es un servicio separado y no parte del tablón.

## Captura de anuncios y cobertura

La lectura local se ejecutó con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`. El resultado guardado está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- 316 avisos con IDs únicos: 304 de la sede anterior y 12 de la actual.
- Se consultaron 2 páginas de índice y 316 fichas, 318 páginas correctas en total; no hubo fallos de página ni páginas siguientes expuestas.
- Los 304 registros históricos tienen fecha de publicación documentada entre `2016-10-13` y `2026-08-26`; 25 incluyen fecha final. Los 12 actuales abarcan `2026-08-28` a `2026-12-03`; todos incluyen fecha de publicación y fecha final.
- El archivo histórico expone la categoría de grupo «01. Nuestro Ayuntamiento» en sus 304 avisos. No expone procedimiento separado. En las fichas actuales se conserva `codigo_anuncio` cuando la sede lo muestra; no se convierte ese código en expediente.
- Se conservaron los enlaces oficiales a documentos: 732 enlaces en 300 avisos históricos y 23 enlaces en los 12 actuales. Las fichas no exponen una descripción separada del título.
- La lectura se marca `truncated: true`: la sede antigua dice cubrir publicaciones anteriores al `2026-08-27` y la fila más antigua del tablón actual es `2026-08-28`. No hay registro visible para el día de transición `2026-08-27`; no se afirma cobertura completa de ese día. Los avisos disponibles sí se escribieron y quedan en estado pendiente de clasificación.

No se amplió la captura con el BOPA general del Principado ni con la plataforma general de contratación: no son espejos dedicados del tablón municipal. Pueden servir para búsquedas independientes, pero su ausencia no es un fallo de este lector.

## Planeamiento y otros módulos

El Ayuntamiento enlaza el [Registro de Planeamiento y Gestión Urbanística de Asturias](https://www.aytoteverga.org/normativa-urbanistica). La consulta oficial [RPGUR de Teverga](https://www54.asturias.es/rpgur/action/gestionConsulta?idInstrumento=1815&method=retrieve) confirma el «Plan General de Ordenación de Teverga - vigente», expediente `C-0314/06`. El adaptador conserva las fechas explícitas de prioridad, aprobación y publicación, el [documento oficial del BOPA](https://sede.asturias.es/bopa/2007/07/14/20070714Su1.pdf) y el [visor urbanístico](https://sigvisor.asturias.es/visorurbanismo/?id_instrumento=1815). No se inventa geometría; el registro aporta el enlace a un visor, no una geometría lista para esta captura. `proyectos.enabled` permanece activo.

No se verificó un registro público oficial de licencias concedidas (`licencias.enabled: false`). No hay una fuente municipal de horarios que justifique un calendario (`schedule.enabled: false`).

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_teverga` ejecutó 4 pruebas correctamente. Cubren avisos de empleo, unión y deduplicación de páginas históricas, IDs y fechas del tablón actual, y el registro de planeamiento.
