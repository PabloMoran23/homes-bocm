# Bareyo — INE 39011

Verificado el 2026-12-06. La captura de anuncios usa el tablón oficial de la
sede electrónica municipal, alojada en esPublico Gestiona:
https://bareyo.sedelectronica.es/board/ . La página de inicio de la sede enlaza
el mismo tablón en https://bareyo.sedelectronica.es/info.0 . No se encontró un
espejo municipal dedicado en otro organismo ni un archivo oficial separado; el
propio listado público incluye avisos antiguos (fechas de 2012 en adelante).

## Anuncios

Se configuró el lector Gestiona compartido con `anuncios.enabled: true` y la
URL oficial `/board/`. La lectura en vivo respondió correctamente y recorrió la
página inicial y dos peticiones Wicket «Mostrar más» (3 páginas/listados en
total; 2 clics), sin truncamiento. Capturó **49 anuncios**, todos marcados por
el pipeline como pendientes de clasificación. Sus IDs se generan con host de
sede e ID UUID estable del documento.

El origen expuso fecha de publicación, expediente, procedimiento, categoría,
descripción e ID documental para los 49 registros. No expuso fecha de fin para
ninguno. Fechas de publicación observadas: 2012-07-27, 2013-04-16,
2013-05-17, 2013-06-11, 2013-07-09, 2013-07-11, 2013-08-13, 2014-02-28,
2018-05-02, 2024-12-23, 2026-03-11, 2026-11-24 y 2026-11-25. Categorías
originales observadas: Órganos de gobierno (34), Anuncios (9), Presupuesto
(4), Empleo Público (1) y Urbanismo (1). No se filtraron anuncios por tema.

La captura local se guardó en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`; estado `complete: true`, `rows: 49`, `clicks: 2`.
Los enlaces de cada registro apuntan al preview oficial de la sede; ese preview
es el detalle/documento publicado. No se encontró un índice de archivo aparte.
La portada municipal es https://www.aytobareyo.org/ y confirma que la sede es
un canal municipal. El Boletín Oficial de Cantabria es un boletín provincial
general, no un espejo dedicado del tablón, y queda fuera de esta captura. La
plataforma estatal de contratación también es un servicio separado y queda
fuera.

## Planeamiento y proyectos

La web municipal publica documentos históricos de planeamiento, incluidas las
[Normas Subsidiarias](https://www.aytobareyo.org/ayuntamiento/urbanismo/normas-subsidiarias/)
y documentos de la [segunda aprobación inicial del PGOU](https://www.aytobareyo.org/ayuntamiento/urbanismo/2a-aprobacion-inicial-pgou/).
Son documentos de instrumentos de planeamiento, no un inventario o feed fiable
de expedientes/proyectos activos con publicaciones actualizadas. Por ello
`proyectos.enabled: false`; no se presenta la documentación estática como una
captura normal de proyectos. `licencias.enabled: false` porque no se encontró
un registro público de licencias concedidas verificable.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bareyo`
ejecutó 2 pruebas correctamente. Cubren un aviso no urbanístico, URL/fecha del
documento y lectura de una segunda página. La captura se ejecutó mediante
`municipio.anuncios_runner.update` con `manifest._output_dir` en el directorio
local `evidence/`.

Licencias y proyectos tienen salida vacía en el adapter porque no se verificó
una fuente de esos registros. `schedule.enabled: false` y
`geocode.jitter_missing: false`.
