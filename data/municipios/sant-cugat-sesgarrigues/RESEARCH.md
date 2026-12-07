# Sant Cugat Sesgarrigues — INE 08206

## Fuentes verificadas

- [Anuncis / Edictes del Ayuntamiento](https://www.santcugatsesgarrigues.cat/ajuntament/anuncis-edictes)
  explica que el tablón oficial es el e-Tauler AOC y enlaza al tablón municipal.
- [Tauler d'edictes i anuncis de la Seu-e](https://seu-e.cat/ca/web/santcugatsesgarrigues/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
  es el espejo municipal de acceso; conduce al mismo servicio AOC.
- Tablón y API públicos: [e-Tauler](https://tauler.seu-e.cat/inici?idEns=820680001),
  listado `/api/edictes`, detalle `/api/edictes/{id}` y evidencia firmada
  `/api/edictes/{id}/evidencia?ens=820680001`. El API de listado expone un archivo
  conjunto con avisos activos e históricos.
- Fuente separada de proyectos: [Aprovació d'instruments de Planejament
  Urbanístic](https://www.santcugatsesgarrigues.cat/ajuntament/163-informacio-oficial/aprovacio-dinstruments-de-planejament-urbanistic).
  La página municipal describe la lista como planes, proyectos e instrumentos
  aprobados por el Ayuntamiento. Sus nueve fichas enlazadas se capturan en la
  salida normal de proyectos, sin mezclarlas con los anuncios.
- La página general de planeamiento de la Seu-e remite también al [RPUC](https://dtes.gencat.cat/rpucportal/)
  y al [MUC](https://dtes.gencat.cat/muc-visor/). Son útiles como registros
  oficiales de contexto, pero no se agregan como una segunda lista de anuncios.
  No se consultan el BOPB general ni el servicio de contratación independiente:
  quedan fuera del tablón municipal según el alcance de captura.

## Captura de anuncios

Captura en vivo mediante `municipio.anuncios_runner.update`, con
`manifest._output_dir` establecido en `evidence/`. El API de AOC devolvió seis
páginas (tamaño solicitado 100): cinco páginas de 100 registros y la última de
1, 501 registros únicos en total. Se recorrieron todas las páginas (`clicks: 5`)
sin filtrar por fechas, materias, categorías ni estado. Etiquetas originales:
490 `HISTORIC`, 9 `ACTIU` y 2 `NO_VISIBLE`.

Metadatos observados en la captura: fechas de publicación 501/501, fechas de fin
501/501, expediente 501/501, nombre de archivo 501/501, categoría y procedimiento
originales 501/501, descripción 500/501 y enlaces de adjuntos para 499/501. Las
fechas de publicación y retirada se normalizaron a `YYYY-MM-DD`; no se derivaron
fechas de la hora de captura. Cada ID usa el código de entidad y el ID AOC:
`etauler-820680001-{id_edicte}`. La evidencia de publicación AOC seguía accesible
para las dos entradas `NO_VISIBLE`.

**Cobertura parcial de detalle:** AOC devuelve las dos entradas `NO_VISIBLE` en
el listado público, pero el endpoint de detalle deniega ambas con HTTP 403 y
el código `edicte-retirat`; por eso no hay UUID de documento ni enlace
de adjunto para esas dos filas. Ejemplos verificables:

- `https://tauler.seu-e.cat/api/edictes/171185?ens=820680001&locale=ca`
- `https://tauler.seu-e.cat/api/edictes/171154?ens=820680001&locale=ca`
- Evidencia pública alternativa: `https://tauler.seu-e.cat/api/edictes/171185/evidencia?ens=820680001`

Se conservan ambas filas y la captura marca `complete: false` (`truncated: true`)
para no afirmar cobertura de adjuntos completa. Se comprobó además la ficha
municipal de [Projecte Executiu Sales Complementàries Centre Cívic Fase 2](https://www.santcugatsesgarrigues.cat/ajuntament/163-informacio-oficial/projectes-dobres-municipals-en-aprovacio/projecte-executiu-sales-complementaries-centre-civic-fase-2.html),
relacionada con el aviso 171185, que conserva documentación del proyecto; no se
pudo verificar que esos adjuntos sean el mismo documento del edicto denegado.
No se localizó una ficha municipal dedicada equivalente para el aviso 171154.
La lectura sí preserva todo el listado que el API expone, incluidos los avisos
históricos y no visibles.

El detalle de un aviso conserva las clasificaciones originales y enlaza los
documentos mediante la URL estable del API `/api/documents/{uuid}/info?ens=...`;
no se guardan URLs S3 firmadas y temporales. Los originales en
`evidence/etauler-list-page-*.json`, `evidence/etauler-index.html` y
`evidence/etauler-app.js`, junto con `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`, preservan las respuestas y la salida de la
captura local. `evidence/planning-index.html` y las fichas `planning-*.html`
preservan el feed municipal y sus documentos enlazados.

## Proyectos de planeamiento

La lista municipal de instrumentos de planeamiento contiene nueve fichas. Se
capturaron las nueve fichas y sus enlaces a documentos en
`evidence/proyectos.jsonl`; ocho fichas documentan una fecha explícita dentro
del texto, conservada como ISO, y una no documenta fecha. El índice muestra
última actualización 2026-07-16; esa fecha de actualización no se asigna a los
expedientes. No se publican coordenadas ni geometrías verificables en estas
fichas: `lat`, `lon` y `geometry` quedan nulos y `publication_ready` es false.
La lista es un archivo municipal, no una garantía de que sus nueve fichas sigan
en tramitación.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_cugat_sesgarrigues` — 4 pruebas correctas. Cubren un aviso de empleo (no urbanismo), dos páginas del tablón, fallo de página con `truncated`, y la extracción determinista del feed de planeamiento.
- Captura en vivo del runner: 501 avisos, cinco transiciones de página y
  `complete: false` por los dos detalles AOC denegados.
- Captura en vivo del feed municipal de planeamiento: 9 proyectos, todos con
  ficha y enlace documental; `publication_ready: false` por falta de geometría.
- `licencias.enabled: false`, `schedule.enabled: false` y
  `geocode.jitter_missing: false`.
