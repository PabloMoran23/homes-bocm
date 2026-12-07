# La Pobla de Lillet — INE 08166

## Fuentes oficiales y cobertura

- [Seu electrònica municipal, tauler actual](https://lapobladelillet.eadministracio.cat/board/) — HTTP 200. El tablón público Gestiona contiene todos los avisos vigentes que expone; el adaptador lo lee con `municipio.gestiona_board.read_board`, sin filtros.
- [Tauler municipal: explicación y enlaces de archivo](https://www.poblalillet.cat/ajuntament/informacio-oficial/tauler-danuncis-i-edictes) — identifica el e-Tauler AOC y enlaza dos archivos oficiales: [anuncios de 2015–2017](https://www.poblalillet.cat/ajuntament/informacio-oficial/tauler-danuncis-i-edictes/anuncis-del-2015-al-2017) y [anuncios anteriores al 5 de noviembre de 2015](https://www.poblalillet.cat/ajuntament/informacio-oficial/tauler-danuncis-i-edictes/anuncis-anteriors-2015). El primero anuncia 2 páginas y ambas se recorren; el segundo expone una lista.
- [Seu de la Fundació Residència d'Avis](https://residenciadavisdelapobladelillet.eadministracio.cat/board/) — organismo autónomo municipal enlazado desde la web del Ayuntamiento. Se incluye su tablón dedicado como parte de la unión municipal.
- [Planejament urbanístic municipal — POUM](https://www.poblalillet.cat/ajuntament/informacio-oficial/planejament-urbanistic/pla-dordenacio-urbanistica-municipal/poum) — la página municipal enlaza el expediente [263332 del Registre de Planejament Urbanístic de Catalunya](http://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/263332). Se conserva una salida normal de proyectos separada de anuncios. El RPUC proporciona la referencia, pero no se verificó geometría asociada; `publication_ready` es false y las coordenadas/geometría quedan vacías.

La web municipal ofrece archivos históricos antes de noviembre de 2015 y para 2015–2017. Desde entonces el tablón actual expone los anuncios vigentes, no un archivo retrospectivo completo de anuncios retirados de 2018–2026. Esto limita la recuperación histórica a los documentos que el Ayuntamiento conserva públicamente en esos archivos; la lectura de las listas disponibles fue completa. El perfil del contratante de la Generalitat y el BOPB general son feeds distintos, no tablones municipales dedicados, y no se incorporan a esta captura.

## Captura en vivo

Ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- Resultado `ok`, 63 registros, 1 clic/página adicional, `truncated: false`, `complete: true`.
- 9 registros de tablón actual: 8 del Ayuntamiento y 1 de la Residència d'Avis. Todos los 9 muestran fecha, expediente, procedimiento y descripción. El tablón municipal publica categoría original en los 8 registros; valores: `Anuncis` (4), `Ocupació pública` (2), `Ajudes i Subvencions` (2), `Òrgans de govern` (1). El tablón de la residencia publica `Ocupació pública`.
- 54 registros de las dos listas históricas: 35 de 2015–2017 (20 en la página 1 y 15 en la página 2) y 19 anteriores a noviembre de 2015. Todos llevan fecha publicada en el listado; sus fechas van de 2014-04-16 a 2017-11-23. Las listas no exponen campos de categoría, procedimiento ni expediente. Se detectaron y conservaron 169 enlaces de adjuntos en las páginas de detalle.
- Las 63 fechas que la fuente documenta se normalizan a ISO `YYYY-MM-DD`; no se derivan fechas de captura. IDs estables: IDs del lector Gestiona para ambos tablones y hash de URL oficial para entradas del archivo.
- Páginas de lista consultadas: los dos tablones actuales, página 1 y página 2 del archivo 2015–2017, y la lista anterior a 2015. Se consultaron además las 54 páginas de detalle enlazadas para recoger adjuntos. La página de planeamiento se consultó por separado para `proyectos.jsonl`.
- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la captura. `evidence/source_pages/` contiene copias HTML de las páginas de lista, los tablones y la página del POUM, con URL, estado HTTP y tamaño en `index.json`; `evidence/proyectos.jsonl` conserva el registro de planeamiento.

La fuente actual puede cambiar entre ejecuciones y los avisos retirados dejan de aparecer en el tablón activo. Los 54 documentos archivados sí se conservan en las listas municipales actualmente ofrecidas. No se detectaron páginas fallidas, límites ni ciclos durante esta captura.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_pobla_de_lillet`: 3 pruebas pasaron.
- Captura en vivo del runner: 63 anuncios y `complete: true`.
- Captura del POUM: 1 proyecto, sin fechas ni geometría inventadas.
