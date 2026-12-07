# Llanera de Ranes — INE 46154

Verificación y captura pública: 2026-12-06. La captura municipal de anuncios usa
el tablón oficial de Sedipualba alojado por la Diputación de Valencia. No requiere
sesión ni consulta privada.

## Tablón y cobertura

- [Sede electrónica municipal](https://llaneraderanes.sede.dival.es/default.aspx)
- [Tablón municipal](https://llaneraderanes.sede.dival.es/tablondeanuncios/)
- [Archivo público de anuncios](https://llaneraderanes.sede.dival.es/tablondeanuncios/default.aspx?pub=false)
- [RSS oficial](https://llaneraderanes.sede.dival.es/tablondeanuncios/tablon_rss.aspx)
- [Página oficial del anuncio](https://llaneraderanes.sede.dival.es/tablondeanuncios/anuncio.aspx?id=83820)

El archivo `pub=false` es la vista pública que ofrece certificados y archivo de
anuncios. Tiene un selector WebForms de seis páginas. El adaptador visita la
primera página por GET y las cinco restantes mediante el postback público del
selector; después visita el detalle oficial de cada registro para conservar
fechas, descripción y documentos. No filtra por tema, área ni fecha, y deduplica
por el código estable del anuncio. El RSS y la vista de anuncios actualmente en
exposición se revisaron como listados oficiales adicionales; sus anuncios están
incluidos en el archivo, por lo que su unión no agrega registros duplicados.

Captura ejecutada con `municipio.anuncios_runner.update` y salida en
`evidence/anuncios.jsonl` / `evidence/anuncios_state.json`:

- 6 páginas del archivo visitadas (5 postbacks); 172 detalles oficiales visitados.
- 172 anuncios, `complete: true`, sin páginas repetidas ni fallidas.
- 172 fechas de inicio de exposición y 172 fechas de fin, todas explícitas en el
  tablón; inicio entre `2022-03-31` y `2026-10-23`, fin entre `2022-04-29` y
  `2026-11-15`.
- 172 sellos de publicación con fecha explícita; se conserva la fecha ISO.
- 361 enlaces a documentos adjuntos en los 172 detalles. Se conservan como URLs
  públicas; no se descargan masivamente los ficheros.
- 8 detalles incluyen texto descriptivo. La página muestra un selector de área,
  pero no expone en cada anuncio una categoría, procedimiento o expediente
  individual consistente; no se atribuye el área del filtro a todos los avisos.
  El detalle publica su código de anuncio, usado en el ID estable.

Incluye asuntos no urbanísticos como candidaturas a jurado, empleo público,
convocatorias del pleno y anuncios presupuestarios, además de publicaciones de
planeamiento y reparcelación. Por ejemplo, el anuncio de candidaturas a jurado se
publicó el `2026-10-23` y estuvo expuesto hasta `2026-11-15`. No se usa el BOP de
Valencia general ni la Plataforma de Contratación independiente como fuentes del
tablón municipal.

## Feed oficial de planeamiento

Se verificó el [Inventario de suelo urbano y urbanizable SU/SUZ de la Generalitat
Valenciana](https://dadesobertes.gva.es/es/dataset/inventario-de-suelo-urbano-y-urbanizable-su-suz-en-la-comunitat-valenciana),
publicado por el Institut Cartogràfic Valencià. El recurso oficial expone el
[servicio WFS de planeamiento](https://terramapas.icv.gva.es/0702_Planeamiento?service=WFS&request=GetCapabilities)
y define la capa `InventarioSuSuz`, con geometrías por municipio y estado de
ejecución informativo. Se filtraron los registros cuyo `cod_ine_mun` es `46154`;
la captura verificó 10 registros con polígono, guardados en
`evidence/proyectos.jsonl`. Incluyen `UE-1`, `UE-2`, `SECTOR 1` a `SECTOR 5`,
`AIS 1`, `AIS 2` e `IN-2`. El feed da fechas de aprobación (`2005-03-11` y
`2005-06-16`) y publicación (`2005-11-28`) para siete registros; los otros tres
no traen esas fechas y permanecen vacíos. Los polígonos WKT del WFS se convierten
de su CRS declarado `EPSG:25830` a GeoJSON `EPSG:4326`; no se generan centroides.

El inventario tiene carácter informativo, no acredita por sí solo fase de obra ni
vigencia jurídica. Se mantiene la salida normal de proyectos por tratarse de una
capa oficial municipalmente identificable; los anuncios y documentos originales
siguen en el tablón general. No se verificó un registro público de licencias
concedidas, por lo que `licencias.enabled` permanece desactivado. No se publica
calendario de ejecución (`schedule.enabled: false`).

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_llanera_de_ranes` — 4 pruebas correctas.
- Captura en vivo de anuncios con `municipio.anuncios_runner.update`: 172 filas,
  cinco postbacks, 172 detalles y `truncated: false`.
- Captura directa del feed SU/SUZ: 10 registros, todos con geometría oficial.
