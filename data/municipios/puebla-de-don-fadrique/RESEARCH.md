# Puebla de Don Fadrique: investigación de fuentes

## Tablones y captura

La captura pública se hizo el 6 de diciembre de 2026 con
`municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a
`evidence/`. Resultado: 119 anuncios, 119 IDs únicos, `complete: true`.
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la salida.
Todos los registros quedan `clase: pendiente`.

| Fuente oficial | URL | Lectura y resultado |
| --- | --- | --- |
| Tablón vigente de la Sede Electrónica, Gestiona | https://puebladedonfadrique.sedelectronica.es/board/ | Lector compartido Gestiona. Una página, 13 avisos, cero pulsaciones de «Mostrar más». Fechas publicadas: 2025-02-19 a 2026-12-04. Se conservaron título, URL de previsualización, expediente, categoría, procedimiento y descripción. |
| G·TABLÓN TA164 de Diputación de Granada, enlazado desde la antigua Sede municipal | https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=TA164 | Se activó la consulta pública de históricos y se recorrieron las 10 páginas del paginador (100 filas). En la unión quedaron 99 anuncios tras deduplicar una coincidencia por título con Gestiona. Fechas de publicación: 2023-04-26 a 2025-03-26; hay fecha fin en las 99 filas incorporadas. El listado ofrece número de anuncio, título, descripción para 38 filas y fechas; no da expediente, procedimiento ni categoría por fila. La descarga documental es una acción POST del sitio, sin URL pública directa estable en el listado. |
| Tablón informativo municipal, que declara reunir anuncios de Sede y bandos de Alcaldía | https://puebladedonfadrique.es/tablon.html | Se leyó la única página expuesta: 7 anuncios de Sede, todos incorporados; el filtro «Alcaldía» no exponía filas. Las fechas solo indican día y mes, sin año, por lo que se guardan como texto y no se inventa una fecha ISO. Se conservaron los títulos, expedientes y categorías visibles. La página es un reflejo reciente y no ofrece archivo ni paginación. |

La sede vigente enlaza el servicio anterior desde «Acceso a la antigua sede»:
https://puebladedonfadrique.sedelectronica.es/citizen-service/d8bf2640-c2cf-49b3-af48-e17e3d0acca7
La antigua sede conduce al G·TABLÓN de organismo TA164. Este tablero dedicado
municipal se incluye; no se consulta el BOP provincial general ni el perfil de
contratación como feeds independientes. Las referencias a BOE, BOP u otros
boletines que aparecen dentro de los propios anuncios se conservan como texto
de origen cuando están disponibles.

La unión contiene 13 anuncios Gestiona, 99 anuncios del histórico municipal
G·TABLÓN y 7 filas del espejo municipal. El espejo presenta información repetida
en ocasiones, pero las siete filas actuales no coinciden por título con los
avisos o históricos de los otros dos listados. Los IDs incluyen la identidad de
la sede/documento; no se deduplican avisos distintos solo porque compartan
expediente.

## Planeamiento, licencias y otros pasos

La Sede tiene un trámite «Obras y Urbanismo», que no es un inventario de
expedientes publicados ni un feed de planeamiento. La fuente autonómica acredita
las Normas Subsidiarias y su adaptación, pero no se verificó un feed municipal
fiable de actuaciones o expedientes actuales. Referencia oficial:
https://www.juntadeandalucia.es/boja/2018/103/33.html
Por ello `proyectos.enabled: false`; no se generan proyectos a partir de
anuncios generales. `licencias.enabled: false` por falta de un registro público
municipal fiable. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Verificación local

Comando de pruebas requerido:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_puebla_de_don_fadrique
```

Resultado: 4 pruebas correctas. Cubren avisos que no son de urbanismo, el
contrato/parser Gestiona, paginación del lector compartido y el espejo municipal
sin inventar el año de sus fechas.
