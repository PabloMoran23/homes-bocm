# Villafranca de los Caballeros: fuentes municipales

## Anuncios

El adaptador combina dos publicaciones oficiales, sin filtrar por asunto ni
fecha:

1. [Tablón de anuncios de la sede electrónica](https://villafrancadeloscaballeros.sedelectronica.es/board/), publicado en Gestiona. Se utiliza `municipio.gestiona_board.read_board`; la sede respondió con 3 avisos vigentes y sin botón de páginas adicionales. Conserva título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa cuando constan.
2. [Archivo «Tablón de anuncios» del Ayuntamiento](https://www.villafrancadeloscaballeros.es/ayuntamiento/tabl%C3%B3n-de-anuncios), una lista Joomla con paginación y páginas individuales. Se recorren sus enlaces de paginación y cada noticia pública para conservar fecha de publicación/actualización, texto y adjuntos cuando aparecen.

La portada municipal también expone una selección reciente del tablón, pero no es
un archivo adicional y sus avisos se encuentran en las mismas páginas
individuales. En el lector se deduplican coincidencias por título y fecha. No se
incluye el BOP de Toledo como fuente general ni una plataforma de contratación
independiente: no son espejos dedicados del tablón municipal. El
[BOP de Toledo](https://bop.diputoledo.es/) sigue siendo útil para publicaciones
provinciales oficiales. El resultado de búsqueda
[villafranca.sedipualba.es](https://villafranca.sedipualba.es/aviso-legal.aspx)
corresponde a Villafranca (Navarra, CP 31330), no a Villafranca de los Caballeros,
por lo que se excluyó.

### Captura local

Lectura realizada el 2026-12-07 con `municipio.anuncios_runner.update` y
`manifest._output_dir` establecido en `evidence/`:

- 15 páginas de listado municipal visitadas (`start=0` a `start=140`), con 145 enlaces de anuncios.
- 142 páginas individuales leídas correctamente; 3 fallaron con `TooManyRedirects` (más de 30 redirecciones). Sus entradas de lista se conservaron con el título, la URL y los metadatos visibles. La captura se marca incompleta por estos fallos.
- 3 avisos actuales recuperados del tablón Gestiona.
- Unión: 148 registros (145 de la web municipal y 3 de Gestiona), todos pendientes de clasificación; 145 tienen fecha de publicación explícita, con rango `2023-08-22` a `2026-11-26`; 101 incluyen descripción y 54 adjuntos. Se preservan publicaciones municipales distintas aunque compartan título y fecha.
- No se identificó un procedimiento o categoría original en la lista municipal web aparte de «Tablón de anuncios». Los campos de procedimiento y categoría de Gestiona se conservan cuando están presentes.
- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` contienen la salida y el estado. `evidence/source_pages/` conserva las páginas consultadas, el resumen y las URLs fallidas. El estado dice `complete: false` por los tres fallos de página.

URLs de detalle que no se pudieron abrir en esta captura:

- https://www.villafrancadeloscaballeros.es/ayuntamiento/tablón-de-anuncios/3510-acta%20-baremación%20-definitiva%20-de-provisión%20-de%20-7%20-plazas%20-del%20-dervicio%20-de%20-limpieza%20-del%20-excmo-%20-ayto-%20-de%20-villafranca%20-de%20-los%20-caballeros
- https://www.villafrancadeloscaballeros.es/ayuntamiento/tablón-de-anuncios/3506-acta%20-baremación%20-provisional%20-de%20-provisión%20-de%20-7%20-plazas%20-del%20-servicio%20-de%20-limpieza%20-del%20-ayto-%20-de%20-villafranca%20-de%20-los%20-caballeros
- https://www.villafrancadeloscaballeros.es/ayuntamiento/tablón-de-anuncios/3431-%20resolución-final-alcaldía-consolidación-puestos-deportivos

## Planeamiento y proyectos

La [Junta de Comunidades de Castilla-La Mancha mantiene el portal regional de
planeamiento](https://urbanismo.castillalamancha.es/planeamiento), con acceso a
instrumentos generales y expedientes urbanísticos. No es un registro de obras o
proyectos municipales activos. Por ello `proyectos.enabled` queda en `false`:
no se encontró un inventario municipal fiable de proyectos actuales al que
alimentar la salida normal de proyectos. Esta decisión no afecta a la captura de
anuncios, que conserva también los avisos urbanísticos que aparezcan en las dos
fuentes anteriores. No se habilitan licencias ni agenda y no se generan
coordenadas.
