# Nerpio — INE 02055

Verificación pública en vivo: 2026-12-06. La captura de anuncios completó las
tres listas oficiales accesibles consultadas y produjo 485 filas únicas. No se
filtró por tema, categoría ni fecha.

## Tablones y archivos oficiales

- [Tablón de Anuncios Electrónico de Nerpio (Sedipualba)](https://nerpio.sedipualba.es/tablondeanuncios/default.aspx)
  — listado público, selector «Todas las áreas», nueve anuncios expuestos. Se
  visitó el listado y las nueve fichas individuales; se extrajeron ID oficial,
  título, fechas de exposición, sello de publicación, descripción y documentos.
  Hay nueve fechas de publicación (2021-12-14 a 2026-11-11), ocho fechas de fin
  y 17 enlaces a documentos. No apareció una vista pública separada de anuncios
  vencidos; el índice público presenta los anuncios publicados/expuestos.
- [Tablón municipal y archivo](https://www.ayuntamientonerpio.es/tablon-de-anuncios)
  — archivo Joomla con 40 páginas, incluidos todos los enlaces «start» desde
  `start=12` hasta `start=468`. Se capturaron 476 artículos, con ID de artículo,
  título, texto y 393 enlaces a adjuntos. La lista no publica fechas de creación
  estructuradas, categorías ni procedimientos por artículo; esos campos se
  dejan vacíos. Las fechas mencionadas dentro del texto no se reinterpretan como
  fechas de publicación.
- [Anuncios Breves](https://www.ayuntamientonerpio.es/tablon-de-anuncios/anuncios-breves)
  — lista municipal separada enlazada desde el tablón. Sus dos artículos (IDs
  984 y 716) ya constaban en el archivo principal y se deduplicaron por el ID
  Joomla. No añadió filas.
- La sede enlaza también el [perfil de contratante estatal](https://contrataciondelestado.es/)
  y la web enlaza información urbanística y ordenanzas. Son feeds o páginas
  municipales separados, no tablones de anuncios adicionales. El BOP general
  de Albacete y los feeds de contratación independientes no forman parte de
  esta captura del tablón.

## Captura y límites observados

`NerpioAyuntamientoAdapter.read_anuncios` devuelve la unión deduplicada de las
tres listas, con IDs estables prefijados por la fuente. La ejecución local de
`municipio.anuncios_runner.update` usó `manifest._output_dir = evidence/` y
terminó con `status=ok`, `rows=485`, `clicks=50`, `truncated=false` y
`anuncios_state.complete=true`: nueve filas de Sedipualba y 476 del archivo
municipal. Visitó 51 páginas/fichas en total: 10 páginas de sede (índice + 9
detalles), 40 del archivo principal y una de Anuncios Breves. Los IDs de las
485 filas son únicos. El shared runner marca las capturas como `pendiente`.

Los HTML públicos originales se guardaron en `evidence/source-pages/` con un
archivo `.url.txt` por página. La salida local está en `evidence/anuncios.jsonl`
y `evidence/anuncios_state.json`. No se detectaron páginas fallidas, ciclos ni
topes; no hay una brecha de captura conocida en las listas expuestas.

## Planeamiento y otras capacidades

El [índice municipal de Urbanismo](https://www.ayuntamientonerpio.es/urbanismo)
enumera cuatro documentos/instrumentos verificables: Normas Subsidiarias,
Catálogo de Caminos Públicos, PERI de las calles Escuelas, Partidor y Caños, y
Plan de Ordenación Municipal. Se conservan como inventario separado de los
anuncios. Las páginas documentan el inicio de información previa del catálogo
(resolución de 2018-11-23) y el acuerdo de información pública del POM
(2016-08-18). No se encontraron geometrías o coordenadas verificables, por lo
que las cuatro filas mantienen coordenadas nulas y `publication_ready=false`.
La captura de validación del inventario quedó en `evidence/proyectos.jsonl`.

No se encontró un registro fiable de licencias concedidas; licencias y
planificación horaria permanecen desactivadas. `geocode.jitter_missing=false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_nerpio`
  — 2 pruebas correctas: captura de aviso de empleo no urbanístico y recorrido
  de paginación con registros en más de una página.
- Captura en vivo mediante `municipio.anuncios_runner.update`: 485 anuncios,
  completa y sin páginas fallidas.
- Inventario de planeamiento en vivo: 4 filas; sin coordenadas inventadas.
