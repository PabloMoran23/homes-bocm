# Ribera del Fresno: fuentes oficiales y cobertura

## Anuncios

Se capturan dos listados oficiales sin filtrar por materia:

1. [Tablón activo de la Sede Electrónica](https://riberadelfresno.sedelectronica.es/board/), servido por Gestiona. Se utiliza `municipio.gestiona_board.read_board` para conservar la paginación AJAX y la sesión del tablón. La página de inicio de la [Sede Electrónica](https://riberadelfresno.sedelectronica.es/info.0) enlaza el tablón y muestra también publicaciones recientes.
2. [Archivo histórico del tablón municipal](https://riberadelfresno.es/tablon.php?ini=0), alojado por Diputación de Badajoz para el Ayuntamiento. Se recorren todos los índices numéricos publicados y la página de detalle de cada aviso; se guardan las fechas, descripciones y adjuntos que expone cada detalle.

Captura local requerida, guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`:

- Resultado: 50 avisos deduplicados por ID estable; 16 en el tablón Gestiona y 34 en el archivo municipal. Se visitó la portada Gestiona, se hizo 1 petición AJAX de continuación y se recorrieron los 4 índices del archivo (6 páginas/listados en total, además de los detalles del archivo). `clicks: 5`; `complete: true`; no se observaron páginas fallidas ni bucles.
- Fechas explícitas de publicación: 50/50; desde `2016-03-23` hasta `2026-12-04`.
- Tablón Gestiona (16): categoría, procedimiento, expediente y descripción en los 16; adjuntos documentales directos no expuestos en las filas consultadas.
- Archivo municipal (34): descripción en los 34; adjuntos enlazados en 20; no muestra categoría, procedimiento ni expediente en los listados/detalles consultados.
- El tablón activo incluye anuncios de empleo, órganos de gobierno, avisos y anuncios publicados como referencias al BOP. Se conservan todos. No se consulta el BOP provincial general ni una plataforma de contratación separada: no son tablones municipales dedicados.

El archivo de la web municipal tiene cuatro páginas numeradas, que abarcan `2016-03-23`–`2024-11-05`. No ofrece una página de archivo anterior adicional en la paginación observada. Los avisos activos posteriores se obtienen del tablón Gestiona.

## Planeamiento / proyectos

El [Registro de instrumentos de planeamiento de SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/ripu) es una fuente oficial regional, con filas municipales enlazadas al seguimiento de cada instrumento. Se verificaron seis filas con ámbito exacto Ribera del Fresno, todas con estado `Vigente`: `NNSS.M-007`, `NNSS.M-009`, `NNSS.M-012`, `NNSS.M-013`, `NNSS.M-014` y `NNSS.M-015`. El adaptador consulta también sus seis [fichas SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39940) y recoge título oficial, estado, fechas de aprobación/publicación expresamente indicadas y enlaces de documentos cuando existen. La fecha de la fila del registro se conserva aparte como `fecha_registro`. La ficha de [planeamiento refundido vigente](https://sitex.juntaex.es/SITEX/ptofiguras/viewrefundido/158) complementa el inventario municipal; la web municipal también enlaza [Normativa Urbanística y Planos](https://riberadelfresno.es/plantilla.php?enlace=urbainfraobra).

La captura local de comprobación de este feed produjo seis filas en `evidence/proyectos.jsonl`; no hay geometría verificable en el listado. Se mantiene `proyectos.enabled: true`, `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Prueba

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ribera_del_fresno` — 5 pruebas correctas. Cubren un aviso no urbanístico con campos originales, paginación del archivo, fechas explícitas, selección municipal SITEX y metadatos de ficha de planeamiento.
