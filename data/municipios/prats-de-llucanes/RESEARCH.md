# Prats de Lluçanès: fuentes y cobertura

Investigación y captura verificadas el 2026-12-06. El ámbito de anuncios es el tablón oficial municipal completo, incluidas las publicaciones históricas y todas las materias.

## Anuncios oficiales

- **Fuente principal y archivo:** [e-TAULER de Prats de Lluçanès](https://tauler.seu-e.cat/inici?idEns=817120002), servicio oficial AOC alojado en `tauler.seu-e.cat` con el código de ente municipal `817120002`. La página pública y su API `/api/edictes` devuelven conjuntamente anuncios `ACTIU` e `HISTORIC`; la ficha pública de cada uno usa `/detall?idEns=817120002&idEdicte=…`. No se aplican filtros de materias, fechas ni estado.
- **Enlaces municipales comprobados:** la página de [Seu-e del Ayuntamiento](https://seu-e.cat/ca/web/pratsdellucanes) destaca el tablón; la página de [transparencia Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/pratsdellucanes/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) apunta al mismo acceso municipal. El [portal municipal histórico](https://historic.pratsdellucanes.cat/ajuntament/tauler-anuncis/) conserva un enlace de «Accés al llistat d’anuncis exposats» al e-TAULER. Esas páginas son referencias duplicadas del mismo tablón, no fuentes adicionales ni archivos distintos.
- **Publicaciones capturadas:** 589 edictos deduplicados mediante su ID oficial. Se visitaron las páginas API 0–11 (12 páginas: 11 páginas de 50 y una última de 39) y las 589 fichas de detalle. La API devolvió `totalEdictes=589`; el estado original fue 2 `ACTIU` y 587 `HISTORIC`. No se observó truncamiento, fallo ni repetición de página.
- **Metadatos:** fechas de publicación explícitas para 589/589 registros, de 2019-07-17 a 2026-11-26; fecha de retirada para los anuncios que la fuente informa. La ficha expone categoría de materia en 551/589 y tipo/procedimiento documental en 530/589; no se rellenan los 38/59 vacíos. Los 589 tienen enlace de documento principal a través del servicio público de documentos. Se conservan descripción, categorías originales, procedimiento original, estado, fechas y URL de ficha cuando constan.
- **Cobertura parcial:** ninguna para el archivo que la API del tablón ofrece. El archivo empieza en los registros públicos accesibles del e-TAULER (la fecha más antigua en esta lectura es 2019-07-17); no se afirma cobertura anterior. El tablón antiguo de la web histórica y el acceso de Seu-e no publican listas independientes.

## Planeamiento municipal: salida separada de anuncios

- Se verificó el [índice de Planejament urbanístic de Prats de Lluçanès en CIDO, Diputació de Barcelona](https://cido.diba.cat/normativa_local/8184932/planejament-urbanistic-ajuntament-de-prats-de-llucanes), dedicado al municipio, y se mantuvo `proyectos.enabled: true`. La captura local produjo 9 registros fechados entre 2018-10-23 y 2026-02-26, con boletín, fase de aprobación y enlaces oficiales DOGC/BOP cuando están presentes. Esta fuente sirve para la salida de planeamiento; no se usa como tablón ni se incorpora el BOP provincial general a los anuncios.
- El Ayuntamiento publica el [POUM y sus documentos](https://pratsdellucanes.cat/cat_doc/pla-dordenacio-urbanistica-municipal/). El índice CIDO no proporciona geometría; los registros llevan coordenadas y geometría vacías, y `publication_ready: false`.

## Fuentes fuera de captura

- No se identificó un boletín municipal oficial independiente del e-TAULER. Los boletines locales de actualidad y el archivo de la revista municipal son publicaciones informativas, no tablones de actos administrativos.
- El [Butlletí Oficial de la Província de Barcelona](https://bop.diba.cat/) general y el perfil/servicio de contratación independiente no se ingieren como avisos del municipio. Las referencias de publicaciones urbanísticas alojadas en DOGC/BOP aparecen únicamente en la salida de planeamiento dedicada.
- No se encontraron otros espejos oficiales municipales que expongan un segundo listado de anuncios. El enlace histórico `https://tauler.seu.cat/inici.do?idens=817120002` corresponde al acceso legado del mismo e-TAULER; se conserva como enlace de referencia, no se duplica como feed.

## Evidencia local

La ejecución solicitada de `municipio.anuncios_runner.update` escribió `anuncios.jsonl` y `anuncios_state.json` en `evidence/`. Las respuestas JSON originales de las 12 páginas y 589 fichas se conservaron en `evidence/tauler_pages/`. El resultado fue `status=ok`, `rows=589`, `clicks=11`, `truncated=false`, `complete=true`. La lectura de CIDO escribió `evidence/proyectos.jsonl` (9 filas).
