# Arcicóllar — INE 45015

## Fuentes oficiales y alcance

- Sede electrónica Gestiona: [tablón de anuncios](https://arcicollar.sedelectronica.es/board/). Es el tablón de edictos electrónico municipal. Se lee con `municipio.gestiona_board.read_board`, incluidos los pasos AJAX de “Mostrar más”. En la captura del 6 de diciembre de 2026 devolvió 1 aviso, sin paginación adicional.
- Web municipal: [página Tablón de anuncios](https://www.aytoarcicollar.es/tablon-de-anuncios/) y su [archivo de categoría](https://www.aytoarcicollar.es/category/tablon-de-anuncios/). Se recorrieron todas las páginas accesibles mediante sus enlaces de paginación: 6 páginas en la primera fuente (55 avisos) y 10 en la categoría (31 avisos). Se deduplican por URL/ID estable; las dos listas se solapan.
- La web municipal expone cada aviso bajo una URL propia del tablón; se conserva esa URL, el extracto publicado, la fecha mostrada cuando es explícita y los enlaces presentes en el listado. La sede expone título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista del documento según estén disponibles.
- [Normativa municipal](https://www.aytoarcicollar.es/normativa-municipal/) también existe, pero es una colección de ordenanzas descargables y no un feed paginado de anuncios. El catálogo no se trata como un tercer tablón.
- El [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) es una gaceta provincial general y queda fuera de esta captura. No se encontró un archivo de edictos dedicado a Arcicóllar alojado por la Diputación; se capturan sus edictos desde la sede municipal. La web municipal también enlaza el perfil del contratante, pero el servicio de contratación independiente no es un tablón municipal y no se incorpora.

## Resultado de captura en vivo

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`, el 2026-12-06: **56 avisos**, todos con `clase: pendiente`; 1 de Gestiona y 55 de las listas web municipales, deduplicadas. Estado `complete: true`, `truncated: false`; 10 páginas adicionales de archivo visitadas (5 después de la inicial para cada uno de los dos archivos web; Gestiona no necesitó clics). Evidencia: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La sede aportó título, URL de documento, fecha de publicación 2026-12-04, categoría “Anuncios”, descripción y procedimiento “Contrataciones”; expediente disponible: 426/2026. En el archivo municipal web, 36 de los 55 avisos tenían fecha explícita, con años observados entre 2019 y 2026; 52 incluían descripción/extracto y los restantes se mantienen sin descripción. No se inventan fechas para los avisos sin fecha. Los títulos incluyen asuntos diversos (por ejemplo, desfile de carnaval, vacante de Secretaría del Juzgado de Paz, plan de igualdad, precio de piscina y reglamento de abastecimiento), sin filtro temático.

## Planeamiento y otras fuentes

No se verificó un feed oficial fiable de expedientes o instrumentos de planeamiento: el tablón general sí puede publicar actos urbanísticos, pero no es un inventario de planeamiento. `proyectos.enabled` y `schedule.enabled` quedan desactivados. `licencias.enabled` también queda desactivado porque no se encontró un registro público fiable de licencias. No se publica geometría ni se infieren fechas de aprobación.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arcicollar` pasó. Las pruebas cubren una publicación no urbanística y la paginación/deduplicación de páginas del archivo.
