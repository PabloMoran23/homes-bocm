# Iurreta — INE 48910

## Fuentes municipales verificadas

- [Tablón municipal actual y listado combinado](https://www.iurreta.eus/es-ES/Tramites/tablonanuncios/Paginas/todos-los-anuncios.aspx)
  — HTML público. Presenta los avisos recientes y enlaza el archivo «Anuncios
  anteriores».
- [Directorio del tablón](https://www.iurreta.eus/es-ES/Tramites/tablonanuncios/Paginas/default.aspx)
  — enlaza las listas municipales por categoría y la lista combinada. Se
  recorrieron las listas de Ordenanzas generales y reglamentos, Área
  sociocultural, Urbanismo y medio ambiente, Acción social e igualdad, Euskera,
  Subvenciones y Otros.
- [Archivo de anuncios anteriores](https://www.iurreta.eus/es-ES/Tramites/tablonanuncios/Paginas/anteriores.aspx)
  — paginado mediante `?page=N`; se siguieron todos los enlaces numerados y el
  enlace de siguiente página disponibles durante la captura.
- [Archivo estático del Ayuntamiento](https://www.iurreta.eus/es-ES/Ayuntamiento/tablondeanuncios/Paginas/default.aspx)
  — lista adicional de documentos del tablón, alojados en
  `/es-ES/Ayuntamiento/tablondeanuncios/Documents/`. No muestra fechas de
  publicación o exposición de forma estructurada.
- [Sede electrónica](https://egoitza.iurreta.eus/) redirige al sitio municipal.
  Se encontró el tablón público en las páginas municipales anteriores; no se
  necesitó iniciar sesión ni se eludieron controles de acceso.

El adaptador consulta las dos listas principales, el directorio, el archivo,
las siete listas por categoría y su paginación, y el archivo estático adicional.
Deduplica las listas por URL estable del aviso o del documento. No filtra por
tema, categoría o antigüedad. El BOB general y los servicios generales de
contratación son fuentes separadas, no espejos dedicados del tablón municipal y
no forman parte de esta captura.

## Captura en vivo

Verificada el 2026-12-07 mediante `municipio.anuncios_runner.update`, con
`manifest._output_dir` apuntando a `evidence/`.

- 89 avisos deduplicados, 89 IDs únicos y 89 enlaces a documentos adjuntos.
- 55 páginas de listas visitadas (54 páginas adicionales, reflejadas como
  `clicks: 54` en el estado). La lectura final terminó con `complete: true` y
  `truncated: false`.
- La lista actual reúne 2 avisos. Las páginas de archivo y categoría aportan el
  resto; las siete rutas de categoría se consultan aunque algunas no tengan
  avisos actualmente.
- Categorías originales: 57 `Otros`, 12 `Ordenanzas generales y reglamentos`,
  11 `Urbanismo y medio ambiente`; los 9 documentos del archivo estático no
  llevan categoría estructurada en su página.
- 80 avisos muestran un «Tiempo de vigencia» explícito. Se guardan sus dos
  extremos como `fecha_inicio_vigencia` y `fecha_fin_vigencia`, en ISO; abarcan
  2023-03-28 a 2026-11-17 y 2023-04-24 a 2026-12-31, respectivamente. Los 9
  documentos estáticos no acreditan una fecha de publicación ni de exposición;
  esas fechas quedan vacías.
- La lista muestra título, remitente, categoría, vigencia y documento enlazado.
  No muestra campos estructurados de expediente, procedimiento ni descripción;
  no se infieren.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
  Las capturas nuevas quedan como pendientes de clasificación.

## Planeamiento y cobertura de proyectos

El sitio municipal mantiene una sección de [Urbanismo](https://www.iurreta.eus/es-ES/Urbanismo/Paginas/default.aspx),
con documentos de las Normas Subsidiarias y planeamiento, y una página del
[PGOU](https://www.iurreta.eus/es-ES/Urbanismo/plan-general-ordenacion-urbana/Paginas/default.aspx).
Bizkaia ofrece además el conjunto municipal [Planeamiento urbanístico -
Iurreta](https://www.opendatabizkaia.eus/es/catalogo/planeamiento-urbanistico-iurreta),
descrito como datos generales orientativos del planeamiento vigente; el propio
catálogo aclara que los instrumentos vinculantes son los documentos aprobados
conservados en archivos administrativos. Estas fuentes no conforman un feed
fiable de expedientes de proyectos municipales con fechas y estados
estructurados. Por eso `proyectos.enabled` permanece en `false`; esta decisión
no afecta a la captura independiente de avisos de urbanismo del tablón.

No se verificó un registro público estructurado de licencias concedidas;
`licencias.enabled` y `schedule.enabled` son `false`. Las coordenadas ausentes
no se completan (`geocode.jitter_missing: false`).

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_iurreta` — 4 tests passed.
- Captura en vivo final: `status: ok`, 89 filas, 54 páginas posteriores a la
  primera, `truncated: false`.
