# Investigación municipal: Jabalquinto

## Fuentes oficiales y alcance

- Tablón municipal oficial: [https://jabalquinto.sedelectronica.es/board/](https://jabalquinto.sedelectronica.es/board/). La sede enlaza su tablón público y ofrece «Mostrar más»; el host es Gestiona (`sedelectronica.es`). Se usa el lector común, sin filtros por tema, categoría o fecha.
- Portal municipal: [https://www.jabalquinto.es/](https://www.jabalquinto.es/), que enlaza el tablón de edictos y la sede electrónica.
- Inicio público de la sede, con un extracto del tablón: [https://jabalquinto.sedelectronica.es/info.0](https://jabalquinto.sedelectronica.es/info.0). La captura lee el tablón dedicado, que expone la lista completa con paginación.
- El [Boletín Oficial de la Provincia de Jaén](https://bop.dipujaen.es/) es un boletín provincial general y queda fuera de esta captura. Puede contener publicaciones municipales adicionales, pero no es el tablón de Jabalquinto ni un archivo dedicado a sus edictos.
- La web municipal y el catálogo público de la sede incluyen una sección de Urbanismo y Vivienda, pero no se verificó un feed/inventario municipal fiable de instrumentos o expedientes de planeamiento. Por ello `proyectos.enabled: false`; no se infieren proyectos desde anuncios ni desde el BOP. Si se localiza un inventario oficial verificable, deberá añadirse como salida de proyectos.

## Captura en vivo

El 2026-12-06 se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`. El lector visitó la lista inicial de `/board/` y realizó una petición Wicket AJAX «Mostrar más» para la segunda página. Devolvió 19 avisos únicos, `clicks: 1`, `truncated: false` y `complete: true`. La captura se guardó en `evidence/anuncios.jsonl`; estado en `evidence/anuncios_state.json`.

Los 19 avisos cubren las categorías originales: 10 `Ayudas y Subvenciones`, 6 `Anuncios` y 3 `Empleo Público`. Las fechas explícitas de publicación van del 2025-01-10 al 2026-12-01; 18/19 registros presentan fecha de publicación. La fuente también expone expediente y procedimiento en los registros. Las fechas se normalizaron a ISO-8601; no se crean fechas cuando no aparecen. Los enlaces de documento son URLs públicas absolutas `/preview-document/<UUID>` de la sede. Las clases se dejaron como `pendiente` para la clasificación compartida posterior.

La respuesta final del lector no indicó páginas fallidas, límite alcanzado ni repetición; no se observó truncamiento. No se consultaron archivos históricos aparte del archivo visible en el propio tablón, pues la sede no ofrece otro archivo público dedicado verificado. El tablero refleja los avisos que publica actualmente; esta captura no reconstruye elementos retirados que ya no estén expuestos.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_jabalquinto` pasa dos pruebas: preservación de un aviso de empleo (no urbanismo) y paginación a una segunda página.
