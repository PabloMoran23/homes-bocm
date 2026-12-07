# Camarles — INE 43903

Verificado el 5 de diciembre de 2026 con acceso anónimo y de solo lectura.

## Tablón oficial y cobertura

El portal municipal [Informació Oficial](https://camarles.cat/ajuntament-informacio-oficial/)
enlaza «TAULER D'ANUNCIS» a `https://tauler.seu.cat/inici.do?idens=4390390004`.
Ese enlace redirige al e-TAULER del Consorci AOC:
`https://tauler.seu-e.cat/inici?idEns=4390390004`. La [Seu-e de Camarles](https://seu-e.cat/ca/web/camarles)
y su sección [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/camarles/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
confirman el mismo tablón como fuente oficial. El lector usa su API pública de listado,
detalle y metadatos de documentos (`/api/edictes`, `/api/edictes/{id}` y
`/api/documents/{uuid}/info`), sin autenticación ni escritura.

La consulta sin filtros devuelve conjuntamente anuncios `ACTIU` y `HISTORIC`; no se
limitan temas ni fechas. Se recorrieron las **9 páginas** del archivo (25 registros
en cada una de las ocho primeras y 13 en la última). El resultado de la captura fue
**213 anuncios únicos**, `truncated: false`: **11 activos** y **202 históricos**,
publicados entre **2018-10-19** y **2026-12-04**. La fuente acredita fecha de
publicación en 213/213 y fecha de retirada en 212/213. Los 213 tienen descripción,
clasificaciones de la sede y documento principal accesible. Dos registros tienen
referencias de expediente. No hay un campo de procedimiento distinto en la API.
Las clasificaciones incluyen, entre otras, recursos humanos, urbanismo, recursos
económicos, gobierno y publicación; se conserva el catálogo original completo.
Los documentos conservan su UUID y enlace API estable para volver a resolver la URL
de descarga, además del enlace de descarga entregado durante la captura, que puede
ser temporal.

También se revisó el RSS oficial `https://tauler.seu-e.cat/api/rss?ens=4390390004&locale=ca&page=1`.
Publica 11 avisos activos; sus 11 IDs están incluidos en el listado paginado y no
añade registros distintos. El RSS no sustituye al recorrido que incluye el archivo.

El e-TAULER es el tablero dedicado al municipio y su archivo histórico. El enlace
municipal `https://camarles.cat/ajuntament_tauler_anuncis/` abre un contenido
informativo con un embed de Canva, no un listado público alternativo de anuncios.
El perfil del contratante municipal dirige a la plataforma catalana de contratación,
un servicio independiente fuera de esta captura. El BOPT es un boletín provincial
general, no un espejo municipal dedicado. No se declaran esas fuentes ajenas como
faltantes del tablón. No hubo denegaciones de acceso durante la lectura de la fuente
oficial.

La evidencia local está en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`; los registros conservan los objetos originales de
listado y detalle en `raw`. El estado indica 213 filas, ocho avances de página tras
la inicial y `complete: true`.

## Planeamiento y otros flujos

La página municipal [POUM](https://camarles.cat/poum/) publica documentos del
planeamiento consolidado y algunas modificaciones; no ofrece un inventario fiable
de anuncios o expedientes urbanísticos municipales con ciclo de actualización
verificable. Por ello `proyectos.enabled: false`. Tampoco se verificó un registro
público de concesiones de licencias. `licencias.enabled`, `schedule.enabled` y
`geocode.jitter_missing` permanecen en `false`.

## Implementación y validación

El adaptador no filtra por tema, categoría, estado o fecha. Usa IDs estables con el
código de autoridad AOC y el ID del edicto; conserva título, descripción, fechas,
clasificaciones, referencias, detalles, enlaces y adjuntos cuando la API los ofrece.
Un fallo de página, detalle o adjunto queda reflejado como `truncated: true`.

Comando ejecutado con el intérprete solicitado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_camarles -v
```

Resultado: **2 pruebas correctas**, incluida una regresión de paginación en dos
páginas con un aviso de subvenciones no urbanístico. También se ejecutó
`municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: devolvió
`status: ok`, 213 filas, 8 avances y `truncated: false`.
