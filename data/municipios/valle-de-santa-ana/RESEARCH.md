# Valle de Santa Ana — INE 06148

Investigación y captura: 6 de diciembre de 2026.

## Fuentes oficiales de avisos

- [Tablón virtual municipal alojado por Diputación de Badajoz](https://valledesantaana.es/tablon.php). La página respondió correctamente y mostró «No hay información». La fuente confirma un tablón vacío en esta lectura.
- [Atom oficial del tablón](https://valledesantaana.es/atomtablon.php). Feed Atom válido, sin entradas en la captura.
- [Portal municipal](https://valledesantaana.com/). Su bloque «TABLÓN DE ANUNCIOS» ofrece «Ver más», que conduce al [archivo municipal Actualidad](https://valledesantaana.com/actualidad/). Se recorrieron las 13 páginas del archivo, incluida la paginación `/actualidad/page/2/` a `/actualidad/page/13/`, y se visitaron los detalles enlazados. No se filtraron entradas por tema, categoría ni fecha. Se conservaron las categorías originales cuando estaban indicadas.
- [Archivo municipal de anuncios del BOP](https://valledesantaana.es/bop.php), enlazado desde la portada oficial. Expone 25 avisos municipales, con fecha, número y enlace canónico a cada anuncio del BOP; no mostró controles de paginación ni un archivo histórico adicional.

El BOP general y el [Perfil del Contratante](https://contrataciondelestado.es/) son servicios separados y no se incorporan como fuentes de captura. El listado municipal de BOP sí se captura por ser un archivo municipal específico alojado por la Diputación.

## Resultado y cobertura

La captura ejecutada mediante `municipio.anuncios_runner.update` escribió 153 registros únicos en `evidence/anuncios.jsonl`: 128 del archivo municipal paginado y 25 del índice municipal del BOP. Se visitaron 13 páginas del archivo de actualidad, 128 páginas de detalle de publicaciones, el índice municipal BOP, el tablón virtual y el Atom. Todas las 153 filas tienen una fecha de publicación documentada, entre `2022-10-05` y `2026-12-02`. El archivo de actualidad aporta categoría original en 128 registros y descripción en 93; se capturaron 2 enlaces adjuntos. El índice BOP aporta los números de anuncio `n/aaaa`, fecha y URL oficial; no expone descripción, expediente ni categoría propia en su listado.

Cobertura parcial de detalle BOP: al comprobar públicamente los enlaces canónicos en una lectura secuencial, las primeras seis páginas respondieron y las siguientes devolvieron HTTP 403. Se retuvieron las 25 filas visibles en el índice municipal, incluidos sus enlaces oficiales, pero no se completó el cuerpo/adjuntos de los detalles BOP. Por ello, `BoardResult.truncated` es `true` y `anuncios_state.json` marca `complete: false`; la próxima lectura no retirará anuncios previos por ausencia de registros. No se identificó un espejo oficial alternativo accesible para esos detalles.

El tablón virtual legado y su Atom sí confirmaron estado vacío en esta lectura. No se reportan como fallidos ni se sustituyen por el BOP general. Los IDs combinan identidad de la fuente con el ID de publicación WordPress o número de anuncio BOP; el archivo JSONL conserva título, fecha, categoría original cuando existe, descripción, expediente/número y enlaces disponibles.

## Planeamiento, licencias y calendario

No se verificó un inventario municipal fiable de proyectos o instrumentos de planeamiento; por eso `proyectos.enabled: false`. Los avisos del BOP y del archivo municipal permanecen en la captura de anuncios y no se convierten en proyectos. No se verificó un registro público de licencias (`licencias.enabled: false`). `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valle_de_santa_ana`: 3 tests correctos. Cubren aviso no urbanístico, segunda página del archivo y fecha/número de anuncio BOP.
- Ejecución real de `anuncios_runner.update` con `manifest._output_dir = evidence/`: 153 filas; 12 transiciones de paginación; `truncated: true` por los detalles BOP que devolvieron HTTP 403.
