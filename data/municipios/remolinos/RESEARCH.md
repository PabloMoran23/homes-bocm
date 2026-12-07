# Remolinos: fuentes municipales

## Anuncios

Se capturan dos listas públicas oficiales, unidas por ID y sin filtros temáticos:

1. [Tablón de anuncios de la sede electrónica](https://remolinos.sedelectronica.es/board/), plataforma Gestiona. Se usa el lector compartido `municipio.gestiona_board.read_board` a través del adaptador, conservando el título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha de publicación de cada fila.
2. [Tablón Municipal del Ayuntamiento](https://remolinos.net/ayuntamiento/tablon-municipal/), página municipal con archivo paginado de publicaciones. Se visitan las páginas enlazadas y las fichas de cada publicación; se conservan título, fecha acreditada, resumen/contenido y enlaces a adjuntos disponibles.

El [sitio municipal](https://remolinos.net/) enlaza la sede como su canal electrónico. No se encontró una segunda réplica municipal dedicada alojada por la Diputación. El BOPZ general y la contratación independiente no se suman como feeds: no son tablones municipales dedicados.

### Captura local

Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, ejecutada mediante `municipio.anuncios_runner.update` el 2026-12-06 UTC:

- 17 registros únicos: 8 de Gestiona y 9 de la página municipal, sin duplicados entre ambas listas.
- Gestiona: una página inicial, 0 clics de paginación y 8 filas; las 8 tienen fecha, expediente, procedimiento, categoría y descripción. Fechas de publicación observadas: 2024-12-30, 2026-10-27, 2026-11-24, 2026-11-30 y 2026-12-01. No se expuso fecha de fin ni adjuntos en las filas. Los documentos se enlazan mediante sus URL oficiales `preview-document`.
- Tablón Municipal: 12 páginas visitadas (`/`, `/page/2/` … `/page/12/`) y 9 publicaciones únicas. Las páginas publicitan paginación, pero su contenido repite las mismas 9 fichas; por ello la captura se marca `truncated: true` y `complete: false`, sin presentar el archivo como completo. Se leyeron las 9 fichas: las 9 acreditan fecha y descripción, 6 enlaces de adjunto en total y ninguna categoría, procedimiento, expediente o fecha de fin explícitos. Fechas observadas: 2026-06-03, 2026-08-07, 2026-09-04, 2026-09-18, 2026-10-30, 2026-11-06 y 2026-11-26.
- Resultado del runner: `status=ok`, `rows=17`, `clicks=11`, `truncated=true`. Los 11 clics corresponden a pasar por las 12 páginas municipales; el tablón Gestiona no requiere clics adicionales.

El estado parcial se debe a páginas de archivo con contenido repetido, no a feeds provinciales ajenos. Los datos quedan en clasificación pendiente.

## Planeamiento / proyectos

La página municipal de [Urbanismo](https://remolinos.net/areas/urbanismo-servicios-montes-agricultura-y-medio-ambiente/) enlaza al [archivo SIUa para Remolinos](https://idearagon.aragon.es/SIUa/archivo/buscador?CARPETA=50223_Remolinos&CMUNIINE=50223), el archivo oficial de planeamiento de Aragón. La URL del archivo sirve la aplicación web dinámica (shell HTML) al acceso HTTP directo, pero el registro y su PDF son accesibles. Se conserva un registro verificable: **Modificación parcial nº 1 de las Normas Subsidiarias de Planeamiento**, expediente `COT-50/1993/254`, fecha acreditada `1993-05-13`, [documento SIUa](https://idearagon.aragon.es/archivoSIUa/ConsultaDocumento?CODEXP=COT-50%2F1993%2F254&FECHA=13%2F05%2F1993). El [inventario estatal de planeamiento](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Arag%C3%B3n.pdf) también identifica para Remolinos Normas Subsidiarias de 1988.

Se mantiene `proyectos.enabled: true` y la salida normal de proyectos separada de anuncios. El registro SIUa localizado no demuestra que se haya enumerado toda la serie histórica; el inventario de proyectos se declara incompleto. No se infieren fechas, geometrías ni coordenadas adicionales.

## Otros módulos

- Licencias: desactivadas (`licencias.enabled: false`); no se verificó un registro público fiable de licencias.
- Agenda: desactivada (`schedule.enabled: false`).
- Geocodificación: `jitter_missing: false`.
