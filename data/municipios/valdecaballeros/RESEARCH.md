# Valdecaballeros — INE 06137

Investigación y captura pública: 7 de diciembre de 2026.

## Anuncios oficiales

Se configuraron tres listas oficiales relacionadas con publicaciones municipales:

- [Tablón municipal y archivo](https://valdecaballeros.es/tablon.php), servido por la Diputación de Badajoz para el Ayuntamiento. El archivo ofrece paginación con enlaces numerados y páginas históricas; cada aviso enlaza a su ficha `ver.php?pag=…`. Se recorren todos los enlaces de página detectados, no solo «Siguientes», que salta grupos de páginas. Las fichas se consultan para conservar el texto y enlaces a documentos.
- [Canal Atom del tablón](https://valdecaballeros.es/atomtablon.php), descubierto desde [RSS municipal](https://valdecaballeros.es/rss.php). Sus registros se unen y deduplican por ID estable del documento con el archivo municipal. El feed contiene título, fecha `updated`, texto y enlace cuando el endpoint responde.
- [Tablón público Gestiona](https://valdecaballeros.sedelectronica.es/board/), al que enlaza la sede electrónica del Ayuntamiento. Se lee con `municipio.gestiona_board.read_board`, que mantiene la sesión y sigue «Mostrar más»; se conservan categoría, procedimiento, expediente, descripción y fechas de la fila.

La captura ejecutada mediante `municipio.anuncios_runner.update` escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Esa ejecución obtuvo 100 avisos deduplicados: 99 IDs del archivo municipal y un aviso de Gestiona; 20 de los registros del archivo también aparecieron en Atom. La captura del 6 de diciembre de 2026 (UTC) contiene 100 fechas explícitas, desde `2020-06-19` hasta `2026-12-03`, 92 descripciones, 67 registros con adjuntos y un registro con categoría, procedimiento y expediente explícitos. Las fichas de 10 avisos no se pudieron recuperar en esa lectura. Los anuncios nuevos quedan como `pendiente` para clasificación posterior.

`anuncios_state.json` reporta `clicks: 14` y `complete: false`; los 14 clicks del lector corresponden a 15 páginas de listado obtenidas antes de que terminara esa ejecución. Una lectura pública de comprobación posterior solo pudo reproducir las páginas `tablon.php`, `?ini=10`, `?ini=20`, `?ini=30`, `?ini=40`, `?ini=50` y `?ini=98&pag=10`; el siguiente offset (`?ini=60`) devolvió un bucle de redirecciones. En las fichas también se observaron redirecciones a `https://www.badajoz.es/errores/error403.php` y bucles de redirección. El comportamiento varía entre lecturas: el archivo devolvió resultados en la captura guardada, pero una lectura posterior obtuvo menos páginas. Por ello la cobertura es parcial y `truncated` permanece activo. Las URLs de ficha conservadas en cada aviso permiten localizar los documentos publicados aunque no se haya podido recuperar el detalle durante la captura.

La página municipal [Anuncios en el BOP](https://valdecaballeros.es/bop.php) es un listado del boletín provincial general, no un archivo dedicado exclusivamente al tablón municipal; queda fuera del conjunto capturado. Puede servir para localizar publicaciones oficiales de Valdecaballeros aparecidas en el BOP. La [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) es igualmente una fuente separada, no una lista municipal que deba unirse al tablón.

## Planeamiento, licencias y agenda

No se verificó un inventario municipal fiable de proyectos o planeamiento. La página de [Servicios Administrativos](https://valdecaballeros.es/plantilla.php?enlace=serviciosadministrativos) enumera trámites —incluidas licencias—, pero no publica un registro o feed de expedientes de planeamiento; por eso `proyectos.enabled: false` y `licencias.enabled: false`. No se encontró una agenda vigente que justifique un feed de calendario. `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valdecaballeros`: cinco pruebas correctas. Cubren avisos no urbanísticos, fechas ISO, paginación, extracción de adjuntos, el canal Atom y deduplicación entre el archivo y su espejo.
