# Torrenueva Costa — INE 18916

## Fuentes oficiales de avisos

- [Tablón municipal](https://www.torrenuevacosta.org/tablon-de-anuncios/) — página
  pública de Torrenueva Costa. La vista tenía 200 entradas de la categoría
  «Tablón de anuncios» en la primera captura.
- [Archivo municipal de la categoría](https://www.torrenuevacosta.org/category/tablon-de-anuncios/)
  y API pública de WordPress
  (`https://www.torrenuevacosta.org/wp-json/wp/v2/categories?slug=tablon-de-anuncios`,
  después `/wp-json/wp/v2/posts?categories=29&per_page=100&page=N`). La categoría
  oficial informó 415 entradas; se consultaron sus cinco páginas API, 100 por
  página como máximo. Este archivo extiende la lista visible de 200 y conserva
  las publicaciones archivadas.
- [Sede electrónica alojada por Diputación de Granada](https://sedetorrenueva.dipgra.es/)
  — enlaza el [G·TABLÓN para Torrenueva Costa](https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=TA140TOR),
  una réplica municipal dedicada. La página respondió HTTP 200 y confirma la
  entidad «T.A. de Torrenueva Costa», pero solo entrega el shell JSF y una tabla
  inicialmente vacía con carga pendiente. Presenta filtros por tipo (Documentos
  de transparencia, Edictos, Exposición pública y Anuncios) y una opción de
  históricos. No se pudo obtener una respuesta pública de resultados paginados
  que confirme que la tabla esté vacía o permita recorrer el histórico. No se
  dedujo que carece de avisos: `truncated=true` mantiene visible este hueco.

El [Ayuntamiento de Torrenueva, Ciudad Real](https://www.ayuntamientotorrenueva.es/)
enlaza `torrenueva.sedelectronica.es` como su propia sede electrónica. La captura
corregida de Torrenueva Costa excluye ese tablón y sus siete documentos.

La captura de WordPress conserva todos los posts de la categoría sin filtro por
tema o fecha; la API incluye cuerpo completo, título, URL, fecha de publicación,
categoría original y enlaces encontrados en el cuerpo como adjuntos. Los IDs
incorporan el prefijo del municipio y el ID de WordPress.

## Captura y metadatos

La captura corregida usa `municipio.anuncios_runner.update` con
`manifest._output_dir` dirigido a `evidence/`. Consulta el listado municipal,
la categoría de WordPress y las páginas de la API. El estado registra
`complete: false` porque queda por cubrir el tablón MOAD de Diputación.

- WordPress: 415 avisos, fechas documentadas entre `2020-06-15` y `2026-12-03`;
  415 con fecha, título, URL y categoría original («Tablón de anuncios»), 414 con
  descripción y 415 con enlaces adjuntos (449 enlaces en total). La fuente no
  expone expediente ni procedimiento en campos estructurados.
- MOAD provincial: shell público verificable, pero sin filas de avisos en la
  respuesta inicial y sin recorrido de búsqueda/histórico confirmado; cobertura
  pendiente. No se trataron las opciones de búsqueda como anuncios.

La captura conserva los registros como pendientes de clasificación, sin filtro
temático ni temporal. El [portal de transparencia municipal en
Diputación](https://www.dipgra.es/servicios/areas/transparencia/transparencia-municipal/torrenueva-costa/)
es un índice amplio de transparencia, no un tablón municipal dedicado. El BOP
general y el perfil de contratación son fuentes distintas y quedan fuera de esta
captura, como indica el alcance.

## Planeamiento y licencias

La [sección municipal de Urbanismo](https://www.torrenuevacosta.org/urbanismo/)
publica PGOU, normativa, mapas PDF y enlaces informativos, pero no ofrece un
inventario fiable de actuaciones/proyectos actuales ni un feed con identificadores
y seguimiento. Por eso `proyectos.enabled: false`; los anuncios de información
pública urbanística del tablón sí se capturan entre los avisos generales. No se
verificó un registro público de licencias concedidas (`licencias.enabled: false`).
No se inventan coordenadas; `geocode.jitter_missing: false` y
`schedule.enabled: false`.

## Validación y estado

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_torrenueva_costa` — tres pruebas: aviso no urbanístico con fecha documentada, recorrido paginado y deduplicado del archivo y rechazo del tablón de Ciudad Real.
- Captura en vivo mediante accesos públicos de lectura al listado y archivo municipales. El resultado permanece incompleto por el tablón MOAD.

Estado de cobertura: **parcial** hasta poder recorrer la lista y el histórico del
G·TABLÓN oficial de Diputación. Se conserva la unión del listado y el archivo de
WordPress del Ayuntamiento de Torrenueva Costa.
