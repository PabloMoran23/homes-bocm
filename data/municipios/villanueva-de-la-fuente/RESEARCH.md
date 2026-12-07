# Villanueva de la Fuente — captura municipal

Investigación y captura en vivo: 6 de diciembre de 2026.

## Fuentes de anuncios

- [Tablón electrónico oficial de Gestiona](https://villanuevadelafuente.sedelectronica.es/board/): el lector compartido obtuvo seis avisos. El tablón mostraba `All` y no ofrecía control de paginación en la respuesta observada. Se conservaron título, URL de documento, expediente, procedimiento, categoría, descripción y fecha publicada que expone la tabla.
- [Bandos](https://villanuevadelafuente.es/administracion-municipal/bandos/): 6 entradas, 1 página.
- [Ordenanzas fiscales](https://villanuevadelafuente.es/administracion-municipal/ordenanzas/ordenanzas-fiscales/): 14 entradas, 1 página.
- [Ordenanzas generales](https://villanuevadelafuente.es/administracion-municipal/ordenanzas/ordenanzas-generales/): 9 entradas, 1 página.
- [Empleo público](https://villanuevadelafuente.es/ayuntamiento/empleo/empleo-publico/): 10 entradas, 1 página.
- [Empleo privado](https://villanuevadelafuente.es/ayuntamiento/empleo/empleo-privado/): 200 entradas, 20 páginas.
- [Subvenciones y ayudas](https://villanuevadelafuente.es/ayuntamiento/empleo/subvenciones-ayudas/): 142 entradas, 24 páginas.
- [Becas](https://villanuevadelafuente.es/ayuntamiento/empleo/subvenciones-ayudas/becas/): 2 entradas, 1 página.
- [Licitaciones](https://villanuevadelafuente.es/ayuntamiento/empleo/licitaciones/): 1 entrada, 1 página.

Se leyeron 50 páginas de los ocho archivos web, además de la página del tablón. Las listas emplean paginación `?_page=N`; el lector sigue el enlace publicado de página siguiente y corta con `truncated=true` ante errores, ciclos o el máximo configurado. Las ocho listas respondieron correctamente y no indicaron páginas adicionales al terminar. Las listas web devolvieron 384 entradas; cuatro enlaces repetidos entre archivos se deduplicaron por URL documental, resultando 386 avisos únicos: 6 del tablón y 380 entradas web únicas.

## Captura observada

`evidence/anuncios_state.json` informa `complete: true`, 386 filas y 50 lecturas de página de los archivos web (el tablón inicial no incrementa `clicks`). Las 386 filas tienen ID estable, título y URL HTTP(S). Hay fecha explícita en 101 filas, desde 2017-09-19 hasta 2026-11-26; las demás fechas quedan vacías. Hay descripción en 363 filas y enlace de archivo directo en 29. Los seis registros de Gestiona conservan expediente y procedimiento (cinco de Padrón Fiscal y uno de Certificados o Informes), categoría original `Public announcements` y fecha publicada del 2026-11-19 al 2026-11-26. Las páginas web proporcionan categoría según el archivo temático, fecha cuando está expuesta y URL del documento o de la publicación. No publican expediente ni procedimiento para esas entradas.

La captura incluye empleo, bandos, ordenanzas, ayudas, becas, licitaciones y todos los registros que aparecen en esos archivos; no aplica filtros de tema o fecha. No se encontró un inventario oficial municipal de planeamiento con expedientes o feed fiable: `proyectos.enabled=false`. Licencias y calendario quedan desactivados; no se generan coordenadas ni jitter.

El Boletín Oficial de la Provincia de Ciudad Real es un boletín general, no un espejo municipal dedicado, y queda fuera de esta captura. El perfil de contratante y otros servicios separados de contratación pueden servir para consulta, pero no se incorporan como tablones municipales.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villanueva_de_la_fuente`: correcto (2 tests). Se prueba una publicación de empleo no urbanística y el recorrido completo de una lista con dos páginas. La lectura real se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` fijado a `evidence/`; produjo los 386 avisos indicados.
