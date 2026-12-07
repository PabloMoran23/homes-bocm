# Castropodame: fuentes y captura

## Anuncios oficiales

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` dirigido a `evidence/`. La salida guardada está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Fuentes consultadas:

- [Tablón Gestiona de la sede electrónica](https://castropodame.sedelectronica.es/board/): fuente primaria y accesible. Se visitó la página inicial y se siguió una petición AJAX de «Mostrar más». Se obtuvieron 17 anuncios y no se aplicó ningún filtro por asunto, categoría o fecha. Cada fila ofrecía título, descripción, expediente, procedimiento, categoría original (`Anuncios`), fecha de publicación y enlace de vista previa del documento. Los 17 registros tienen fecha documentada entre 2025-02-10 y 2026-12-02.
- [Archivo de bandos de Castropodame Informa (Bandomovil)](https://www.bandomovil.com/web.php?id=9&municipio=castropodame&sec=bando): archivo municipal adicional, paginado. Se visitaron las páginas `pag=0` a `pag=3`; la primera página anuncia la última página numérica. Se conservaron 51 publicaciones únicas por ID entre las páginas, incluidas todas las categorías expuestas (`Info General` y `Cultura`), sin filtros. Cada registro incluye título, fecha de publicación, categoría, texto disponible y URL del post; 34 registros incluyen enlaces o imágenes adjuntas. El intervalo de fechas publicado va de 2017-04-17 a 2026-11-30. Esta fuente no expone campos separados de expediente o procedimiento.
- [Página «Tablón Anuncios» del sitio municipal](https://aytocastropodame.com/ayuntamiento/tablon-anuncios/): consultada como posible listado oficial adicional, pero devolvió HTTP 500 durante la investigación y la captura. No se pudo comprobar si expone registros distintos. La sede Gestiona y el archivo Bandomovil son alternativas oficiales verificables; se conserva `truncated: true` para reflejar esta fuente fallida.

Resultado de la captura: 68 registros (17 de Gestiona y 51 de Bandomovil), 4 interacciones de paginación en total y 6 páginas accesibles recorridas (2 de Gestiona y 4 del archivo Bandomovil), además del intento fallido a la página municipal. El estado se marca incompleto por el HTTP 500, no por el número de páginas recuperadas. Los nuevos registros quedan como `pendiente` para clasificación posterior. Los IDs llevan la identidad de su fuente; los IDs de posts repetidos entre páginas de Bandomovil se incorporan una sola vez.

Enlaces oficiales útiles fuera de este alcance de captura:

- [Inicio de la sede electrónica](https://castropodame.sedelectronica.es/)
- [Boletín Oficial de la Provincia de León](https://bop.dipuleon.es/): boletín provincial general; no se captura como feed separado porque no es un archivo dedicado al tablón municipal.
- [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León](https://servicios.jcyl.es/PlanPublica/default_plau.do): registro autonómico de instrumentos de planeamiento; no se verificó un feed municipal de proyectos urbanísticos.

## Proyectos, licencias y otros servicios

No se encontró un feed municipal fiable de proyectos urbanísticos. El archivo PLAU es un registro de instrumentos de planeamiento y no un feed de proyectos municipales, por lo que `proyectos.enabled` queda en `false`. El tablón de anuncios sí conserva los avisos relacionados con urbanismo junto con el resto de publicaciones. No se verificó un registro público fiable de licencias concedidas; `licencias.enabled` queda en `false`. `schedule.enabled` queda en `false` y `geocode.jitter_missing` en `false`.

## Verificación local

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_castropodame` ejecutó tres pruebas: conservación de un aviso no urbanístico, paginación Gestiona y paginación del archivo Bandomovil. Las pruebas son deterministas y no requieren acceso de red.
