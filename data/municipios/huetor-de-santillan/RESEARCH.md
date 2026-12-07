# Huétor de Santillán — fuentes municipales

## Tablón oficial

- Tablón municipal Gestiona: <https://huetordesantillan.sedelectronica.es/board/>
- Sede electrónica y resumen de anuncios: <https://huetordesantillan.sedelectronica.es/info.0>
- Página de validación documental de cada aviso: cada registro contiene un enlace público `preview-document` en la sede.
- Portal municipal: <https://huetorsantillan.com/> (enlaza a la sede electrónica).

La sede oficial usa Gestiona, por lo que `anuncios_update` usa el lector compartido sin filtros. En la captura local del 2026-12-06, el tablón devolvió 7 avisos en la página inicial, 0 clics AJAX, `truncated=false` y `complete=true`. La respuesta HTML contiene las 7 filas y no expone control «Mostrar más», paginación adicional ni enlace de archivo del tablón. Revisé también el resumen de la sede; no es una lista separada que requiera unión. No encontré un archivo público de avisos antiguos. Las fechas explícitas de publicación cubren 2024-03-15 a 2026-12-04; ninguna fila mostró fecha final. Las siete filas incluyen expediente, procedimiento y categoría («Anuncios»), y conservan la descripción y URL de vista documental cuando se muestran. Las fechas no impresas se dejan vacías.

La captura incluye avisos de más de una materia, como cifras del censo electoral, una propuesta de ayudas, edictos sobre amianto y una lista de jurado popular. Se conserva el tablón completo, sin selección por categoría, fecha o palabras clave.

El Boletín Oficial de la Provincia de Granada está en <https://bop.dipgra.es/>. Es un boletín provincial general, no un espejo o archivo dedicado exclusivamente al tablón municipal, por lo que queda fuera de esta captura. Puede servir como enlace de consulta para anuncios municipales publicados allí. La plataforma independiente de contratación también queda fuera del alcance del tablón municipal.

## Planeamiento y licencias

La sede ofrece la sección de trámites «Urbanismo y Vivienda»: <https://huetordesantillan.sedelectronica.es/dossier.0>. La sección lista formularios (por ejemplo, solicitudes de actuación y aprobación de planeamiento), no un inventario de instrumentos aprobados, expedientes de planeamiento publicados ni un feed de proyectos. No verifiqué otra fuente municipal fiable con ese inventario. Por ello `proyectos.enabled=false`; la cobertura de proyectos urbanísticos no está disponible en esta captura. Tampoco se verificó un registro público fiable de licencias concedidas (`licencias.enabled=false`).

## Evidencia y validación

- `evidence/huetor-de-santillan-board.html`: respuesta HTML del tablón consultado en la captura local.
- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: captura local producida por `municipio.anuncios_runner.update`; 7 filas, `complete=true`.
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_huetor_de_santillan` (2 pruebas correctas). Comprueban un aviso no urbanístico y paginación Wicket de varias páginas con deduplicación.
