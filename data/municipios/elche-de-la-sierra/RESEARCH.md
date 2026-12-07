# Elche de la Sierra: fuentes y captura

## Fuentes oficiales consultadas

- [Tablón electrónico actual](https://elchedelasierra.sedipualba.es/tablondeanuncios/default.aspx), alojado en la sede oficial Sedipualba del Ayuntamiento. Contiene anuncios vigentes de todas las áreas.
- [Archivo de anuncios publicados](https://elchedelasierra.sedipualba.es/tablondeanuncios/default.aspx?pub=false), expone anuncios expirados y fue recorrido junto con el tablón actual.
- [RSS oficial del tablón](https://elchedelasierra.sedipualba.es/tablondeanuncios/tablon_rss.aspx), también consultado y unido por el ID estable del aviso.
- Cada aviso enlaza su ficha oficial `anuncio.aspx?id=…`; las fichas exponen los documentos adjuntos.
- La web municipal enlaza la sede como su canal electrónico de tablón. La Diputación ofrece [documentación de planeamiento general para el INE 02030](https://www.dipualba.es/planurbanismo/02030/), pero no se verificó un feed de expedientes de proyectos/actuaciones actuales. Por ello `proyectos.enabled=false`. El BOP de Albacete y plataformas generales de contratación no se capturan: no son espejos dedicados del tablón municipal.

## Captura en local

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`. Resultado: `status=ok`, 31 avisos deduplicados, `truncated=false`. Se leyeron tres páginas fuente (tablón actual, archivo `pub=false`, RSS) y 31 fichas de aviso: 34 páginas HTTP en total. Las cuatro filas actuales también aparecen en RSS; el archivo aporta 27 filas adicionales. No se encontraron enlaces de página siguiente en la respuesta real; el test de regresión simula un enlace visible a la página siguiente para verificar recorrido y unión. El archivo público mostró 27 filas, sin paginador aparente.

Todas las 31 fichas capturadas incluyen fecha de publicación y fecha de fin expresamente mostradas en la lista, entre 2025-01-27 y 2026-12-01 para publicación. Se capturaron adjuntos en las 31 fichas. El portal no expuso categoría, expediente, descripción ni procedimiento estructurados de forma identificable durante esta lectura; quedan vacíos. Los títulos incluyen asuntos diversos (por ejemplo, empleo, edictos, bandos, ordenanzas e inventario de caminos), sin filtros temáticos.

La captura JSONL y el estado de ejecución se conservaron en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` en el directorio de evidencia del trabajo. El estado registra 31 filas y lectura completa. La consulta es pública y de solo lectura.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_elche_de_la_sierra -v` pasa. Incluye un aviso no urbanístico y recorrido de dos páginas simuladas.
