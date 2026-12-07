# Les Borges del Camp: fuentes y captura

## Tablón municipal

- La página oficial de la [Seu-e del Ayuntamiento: Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/lesborgesdelcamp/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) enlaza el servicio AOC [e-TAULER](https://tauler.seu-e.cat/inici?idEns=4303110007), identificado por el código de entidad `4303110007`.
- La aplicación presenta una lista paginada y una vista de históricos. La API pública de listado consultada es `https://tauler.seu-e.cat/api/edictes?ens=4303110007&locale=ca`; se recorrieron sus páginas 0–19 (20 páginas, 25 filas salvo las 23 de la última). No se aplicaron filtros por tema, estado ni fecha. El resultado incluye avisos de empleo, urbanismo, presupuesto, normativa, ayudas y las demás categorías que publica el ente.
- Se consultaron los detalles públicos en `/api/edictes/{id}?ens=4303110007&locale=ca` para conservar descripciones, clasificaciones originales, estados y referencias de documentos. El endpoint de evidencia `/api/edictes/{id}/evidencia?ens=4303110007` proporciona, cuando está disponible, el expediente y el nombre del archivo. Los enlaces estables de documentos se conservan como rutas oficiales `/api/documents/{uuid}/info?ens=4303110007`.
- El RSS oficial (`https://tauler.seu-e.cat/api/rss?ens=4303110007&locale=ca&page=1`) anuncia 9 resultados y corresponde al conjunto vigente; se verificó contra la lista completa, que también contiene el archivo histórico. No se captura aparte porque esos registros forman parte de la misma lista paginada y el RSS no amplía la cobertura.
- La lectura en vivo del 2026-12-06 recorrió 20 páginas de listado, 498 detalles y 498 evidencias; produjo 498 avisos con identificadores estables por `id_edicte`: 9 `ACTIU`, 487 `HISTORIC` y 2 `NO_VISIBLE`. Las fechas de publicación explícitas van de 2016-01-26 a 2026-11-26; 354 registros tienen fecha de retirada y 144 no la muestran. Categorías originales y descripciones: 498 cada una; clasificación `Procedència`: 458; el API no publica un campo de procedimiento distinto. Se obtuvieron 496 detalles/documentos y 498 nombres de fichero; el expediente aparece en 493 evidencias XML.
- Cobertura parcial identificada: los detalles de los edictos `182425` ("Residència-Anunci baremació borsa de treball d'auxiliars de neteja i cuina") y `182422` ("Residència-Anunci baremació borsa de treball d'auxiliars de geriatria") devuelven HTTP 403 con `edicte-retirat` / «no és visible». El listado público sí proporciona sus títulos, publicación (2018-11-29), clasificación, estado `NO_VISIBLE` y descripción. El endpoint de evidencia de ambos es accesible y se consulta igualmente. El lector conserva esa metadata disponible y marca `truncated` por el rechazo de los detalles para evitar afirmar completitud plena.
- El BOPT general provincial y el perfil de contratante son fuentes separadas, no espejos dedicados del tablón: se dejan fuera del conjunto municipal. El enlace al perfil de contratación está en la portada de la Seu-e. El e-TAULER recoge los anuncios municipales que el ente publica en su tablón.

## Planeamiento (salida de proyectos)

- La página oficial de [Planejament urbanístic](https://seu-e.cat/ca/web/lesborgesdelcamp/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) acredita un inventario del POUM con 30 documentos municipales y enlaza el [RPUC de la Generalitat para el municipio 43031](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43031). Se conserva una salida de proyecto distinta de los anuncios, con el inventario documental enlazado.
- No se infieren fechas de aprobación, coordenadas ni geometrías a partir de los documentos. La cobertura de proyectos es el inventario publicado del POUM; no constituye un inventario separado de cada proyecto de obra.

## Otras capacidades

- No se ha configurado un registro público de licencias concedidas: `licencias.enabled: false`.
- No se ha verificado una fuente de ejecución/programación para cronograma: `schedule.enabled: false`.
- Se conserva la configuración `geocode.jitter_missing: false`.
