# Quero (Toledo): fuentes municipales

## Tablón y publicaciones

La sede electrónica oficial es Gestiona. La web municipal enlaza el tablón general y, bajo «Ayuntamiento», dos tablones temáticos separados. Se leen los tres con `municipio.gestiona_board.read_board`; el adaptador combina los resultados por el ID estable de Gestiona. La sede carga páginas adicionales con «Mostrar más»; no se usa `?page=N`.

Fuentes consultadas:

- [Tablón general del Ayuntamiento de Quero](https://tuaytoquero.sedelectronica.es/board/): feed general, con anuncios de cualquier materia y sus páginas sucesivas.
- [Normativa municipal](https://tuaytoquero.sedelectronica.es/board/97521486-f59b-11de-b600-00237da12c6a/): tablón temático enlazado desde la web municipal.
- [Presupuestos Municipales](https://tuaytoquero.sedelectronica.es/board/97579028-f59b-11de-b600-00237da12c6a/): tablón temático enlazado desde la web municipal.
- [Web oficial del Ayuntamiento](https://quero.es/): su enlace «Tablón» lleva al feed general y publica enlaces a los dos tablones temáticos.
- [Sede electrónica](https://tuaytoquero.sedelectronica.es/): identifica la sede municipal y enlaza el tablón general.

La [ficha oficial de Quero del Punto de Acceso General de Castilla-La Mancha](https://pid.castillalamancha.es/45141) también identifica la sede electrónica del Ayuntamiento. No se encontró una réplica del tablón en Diputación: sus enlaces municipales remiten a esta misma sede. El BOP de Toledo es un boletín provincial general y el perfil del contratante es un servicio independiente; no se agregan a esta captura municipal.

## Captura local

Lectura realizada el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` en `evidence/`.

| Fuente | Páginas leídas | Anuncios antes de deduplicar | Resultado |
| --- | ---: | ---: | --- |
| Tablón general | 3 (2 «Mostrar más») | 42 | Completo |
| Normativa municipal | 2 (1 «Mostrar más») | 26 | Completo; los 26 también figuran en el tablón general |
| Presupuestos Municipales | 1 | 0 | Lista vacía confirmada por la sede |
| Unión deduplicada | 6 | 42 | 42 registros; `truncated: false` |

El JSONL de evidencia contiene [anuncios.jsonl](../../../evidence/anuncios.jsonl) y [anuncios_state.json](../../../evidence/anuncios_state.json). Las 42 filas conservan el ID y URL oficial `preview-document`, título, descripción, expediente, procedimiento y categoría originales. Las categorías publicadas son «Ordenanzas y reglamentos» (26), «Anuncios» (8), «Empleo Público» (6) y «Ayudas y Subvenciones» (2); hay 12 valores de procedimiento distintos. La sede da fecha de publicación para las 42 filas, entre 2013-04-17 y 2026-12-02. No publica fecha de fin en las filas. El enlace de descarga de cada vista previa depende de un token de sesión, por lo que la captura conserva la vista previa oficial como URL del documento.

No hubo errores, límites, bucles ni páginas fallidas. La lectura no filtra por tema, categoría ni fecha. Los registros nuevos quedan como `pendiente` para clasificación posterior.

## Planeamiento y demás salidas

No se encontró un inventario municipal de expedientes de planeamiento que sirva como feed fiable y actualizable. La web y la sede ofrecen trámites, pero no una relación verificable de proyectos urbanísticos. La [página de planeamiento municipal de Castilla-La Mancha](https://urbanismo.castillalamancha.es/planeamiento-municipal-cloned) sirve para consultar instrumentos y documentos territoriales, no como feed de publicaciones municipales activas. Por eso `proyectos.enabled` permanece en `false`; no se fabrican proyectos ni coordenadas. `licencias.enabled` y `schedule.enabled` también quedan en `false`, y `geocode.jitter_missing` en `false`.
