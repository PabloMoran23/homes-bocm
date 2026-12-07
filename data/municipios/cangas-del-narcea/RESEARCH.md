# Cangas del Narcea — INE 33011

Investigación y captura verificadas el 2026-12-07 mediante lectura pública HTTP(S), sin autenticación. La sede oficial indica que el tablón nuevo se usa desde el 23/09/2026 y enlaza expresamente el acceso al tablón anterior.

## Tablones y archivos oficiales consultados

- Sede electrónica y tablón actual: https://cangasdelnarcea.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx. La URL pública de Sedipualba https://cangasdelnarcea.sedipualba.es/tablondeanuncios/default.aspx redirige a la URL anterior. Se recorrió la lista activa (28 anuncios en esta captura); todas las filas visibles de la tabla fueron recogidas. Se sigue cualquier enlace explícito de página siguiente.
- RSS que ofrece el propio tablón: https://cangasdelnarcea.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx. Entregó 20 registros; los 20 están también en la tabla de 28. Se incorpora como fuente redundante para no depender de una sola vista y se deduplica por ID oficial de anuncio.
- Archivo municipal anterior a 23/09/2026: la sede actual enlaza https://cangasdelnarcea.sede.e-ayuntamiento.es/action/custom?method=enter&page_index=1. Desde esa página se siguió “Tablón de anuncios y edictos de nuestro Ayuntamiento” a https://cangasdelnarcea.sede.e-ayuntamiento.es/informacionpublica/infopublica.action. La respuesta pública muestra íntegramente 13 tablas/grupos municipales, con 797 publicaciones en esta captura; no ofrecía paginación adicional. Se preserva la categoría original indicada por cada grupo, incluyendo actas de pleno, convocatorias, subvenciones/ayudas, urbanismo, tesorería/intervención, personal/recursos humanos, ordenanzas/bandos y otros edictos municipales.
- Se consultó la sección separada “Tablón de anuncios y edictos de otras Administraciones” del portal anterior, pero se excluyó: no es el tablón municipal. Enlaces útiles fuera de este alcance: BOPA del Principado, https://sede.asturias.es/bopa, y perfil del contratante municipal en la Plataforma de Contratación del Sector Público, https://contrataciondelestado.es/wps/poc?uri=deeplink:perfilContratante&ubicacionOrganica=WK6uftHQmCc%3D. Son servicios separados; no se agregaron como feeds del tablón municipal. La sede anterior también separa un tablón de otras Administraciones, que no se mezcló con el municipal.

## Captura de avisos

El adaptador combina el tablón actual, su RSS y el archivo municipal histórico, y recorre además cada ficha pública de anuncio para guardar los enlaces de descarga expuestos. Los IDs se derivan de la identidad de sede y el ID de publicación. La salida completa está en `evidence/anuncios.jsonl`; estado de la ejecución: `evidence/anuncios_state.json`.

- Resultado de `municipio.anuncios_runner.update`: `status=ok`, 825 registros, `truncated=false`, estado `complete=true`, 0 páginas extra de paginación. Los 20 elementos del RSS se deduplicaron con los 28 de la tabla actual; el archivo aporta 797 avisos adicionales.
- Páginas de lista/feed visitadas: 4 (tablón actual, RSS, entrada del archivo anterior y lista completa del archivo municipal). Se abrieron además las 825 fichas enlazadas (28 actuales y 797 históricas) para recoger adjuntos cuando estaban publicados: 829 URLs fuente en total. El RSS trae 20 registros, todos coincidentes con la tabla actual; la tabla aporta otros 8. No hubo errores de lista ni de fichas.
- Cada uno de los 825 registros tiene una fecha de publicación documentada. Rango: 2012-10-11 a 2026-12-04. 30 exponen también fecha de fin, en el rango 2026-12-09 a 2027-12-31. El archivo antiguo aporta las categorías de grupo originales (797); la tabla y los detalles actuales no publican categoría/procedimiento, expediente ni descripción como campos accesibles, por lo que se dejan vacíos. Los 825 registros tienen al menos un enlace de descarga expuesto; total: 2.521 enlaces de adjuntos (algunas fichas publican varios ficheros).
- Todos los registros se dejan `clase: pendiente` para clasificación posterior. No se filtraron por tema ni fecha. Las publicaciones nuevas cubren avisos de empleo, ayudas, actas, actuaciones urbanísticas, comunicaciones de otras entidades publicadas en el tablón municipal y otros asuntos.

## Planeamiento y proyectos

- Índice municipal de instrumentos: https://www.ayto-cnarcea.es/instrumentos-de-planeamiento. Publica el inventario de las Normas Subsidiarias y documentación asociada.
- El Ayuntamiento enlaza su Registro Urbanístico: https://www.ayto-cnarcea.es/registro-urbanistico, que dirige al Registro de Planeamiento y Gestión Urbanística del Principado. La ficha pública vigente verificada es https://www54.asturias.es/rpgur/action/gestionConsulta?idInstrumento=1186&method=retrieve. Identifica las Normas Subsidiarias de Planeamiento Municipal de Cangas de Narcea, expediente C-0635/02, como vigentes. La ficha documenta acuerdo definitivo 2002-06-26, publicación BOPA 2002-08-10 y texto refundido publicado 2003-06-14; enlaza el documento en https://sede.asturias.es/bopa/2003/06/14/20030614Su1.pdf.
- Se mantiene `proyectos.enabled=true` y se emite el instrumento vigente como proyecto/instrumento de planeamiento. La ficha pública no ofrece geometría descargable, así que coordenadas y geometría quedan nulas y `publication_ready=false`. No se sustituyen por centroides. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Validación

- Comando: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cangas_del_narcea` — 4 tests pasan. Se prueba un aviso no urbanístico, fechas ISO, categoría/procedimiento de archivo, unión de fuentes y paginación con dos páginas, además de la ficha de planeamiento sin coordenadas inventadas.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir = Path("evidence")`: 825 registros, completa, sin errores.
- Extracción en vivo del feed de proyectos: 1 instrumento vigente del RPGUR, sin geometría.
