# Investigación de Mendaro

## Fuentes de anuncios verificadas

- Tablón/archivo municipal en español: <https://www.mendaro.eus/es/tablon-anuncios>. El sitio oficial enlaza también el equivalente en euskera desde su navegación y muestra el enlace «Ver Tablón de Anuncios».
- Espejo oficial de la sede Gestiona, enlazado desde el sitio municipal: <https://mendaro.egoitzaelektronikoa.eus/board>. Se usa el lector Gestiona compartido para recorrer el listado público, conservando procedimiento, categoría, expediente, descripción y las fechas que publica.
- En el acceso del 2026-12-06, el archivo municipal mostró 20 páginas públicas del paginador Liferay (`_cur=1` a `_cur=20`, 10 entradas por página salvo la última). Se visitaron las 20 páginas: 193 registros de archivo deduplicados, fechados entre 2016-02-05 y 2025-03-04. Cada registro tenía fecha de inicio, fecha de fin, descripción y enlace de documento; 14 mostraban un expediente reconocible en el texto. El archivo no expone campos separados de categoría o procedimiento.
- El espejo Gestiona mostró 6 anuncios en una página, sin botón «Mostrar más»: 6 registros fechados entre 2026-10-28 y 2026-11-24, todos con expediente, procedimiento, categoría y descripción; no se publicó fecha fin. Se recogieron todas las categorías sin filtrar.
- La captura de ambos feeds fue la unión de 199 anuncios; los 6 registros Gestiona no coincidían con registros del archivo por título/fecha. No hubo errores ni truncamiento. `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la captura, sus metadatos y enlaces de origen/documentos; estado `complete: true`.

El archivo de la web y la sede son tablones municipales dedicados. No se incorporan el Boletín Oficial de Gipuzkoa general ni servicios generales de contratación: son feeds distintos, no el tablón municipal. Enlace útil al perfil de contratante: <https://www.mendaro.eus/es/perfil-contratante>; no se integra en la captura.

## Planeamiento y otros feeds

La página municipal de Urbanismo (<https://www.mendaro.eus/es/urbanismo-brigada>) expone documentos del Plan General de 2008 y de una modificación puntual de 2019, junto con otros documentos sectoriales. La página «Proyectos» (<https://www.mendaro.eus/proiektuak>) contiene proyectos antiguos (incluido un inventario 2014-2017), pero no ofrece un registro verificable de actuaciones urbanísticas actuales con estado o fechas de publicación. Por esa razón `proyectos.enabled` permanece en `false`; la modificación del plan que llegue a publicarse en el tablón queda incluida en anuncios. No se verificó un registro público de licencias.

Licencias y agenda permanecen desactivadas, y `geocode.jitter_missing` es `false`.

## Verificación local

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mendaro -v` ejecutó 2 pruebas correctamente, incluida una captura simulada de dos páginas y un aviso no urbanístico. La captura en vivo se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: 199 filas, 19 transiciones de página del archivo, sin truncamiento.
