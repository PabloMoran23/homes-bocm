# Torre del Bierzo — fuentes oficiales

## Anuncios

Fuente principal: [tablón oficial de la sede electrónica](https://torredelbierzo.sedelectronica.es/board/), una sede Gestiona. Se leyó mediante `municipio.gestiona_board.read_board`; la adaptación agrega la sección municipal adicional titulada «Tablón de anuncios» y la lista de ordenanzas enlazada desde ella.

Fuentes municipales consultadas:

- [Web oficial del Ayuntamiento](https://torredelbierzo.es/): la sección «Tablón de anuncios» enlaza la publicación «Renovación del alumbrado público en el municipio de Torre del Bierzo» y la página de ordenanzas vigentes.
- [Publicación del alumbrado](https://torredelbierzo.es/renovacion-del-alumbrado-publico-en-el-municipio-de-torre-del-bierzo/): fecha de publicación documentada 2025-01-21; incluye dos PDF («Descripción del proyecto» y «Plan estratégico»), conservados como adjuntos.
- [Ordenanzas vigentes](https://torredelbierzo.es/ordenanzas-vigentes-ayuntamiento-torre-del-bierzo/): se capturaron los 19 PDF enlazados en esa lista, con el título visible y la URL de cada documento. La página no documenta fechas de publicación; no se derivaron fechas de la ruta de carga de los ficheros.

La captura local de `municipio.anuncios_runner.update` visitó el tablón inicial y una página AJAX «Mostrar más» (13 avisos en total), la portada municipal, la página de alumbrado y la lista de ordenanzas. Resultado: 33 registros únicos: 13 avisos de Gestiona, 1 publicación de la sección municipal y 19 ordenanzas enlazadas. El estado guardado en `evidence/anuncios_state.json` informa `complete: true`, un clic y 33 filas. No hubo errores ni truncamiento.

En el tablón Gestiona se documentan título, expediente, procedimiento, categoría, descripción y fecha de publicación. Hay 13 fechas, desde 2025-02-07 hasta 2026-12-01; no se observaron fechas de fin. El registro conserva también el UUID y el enlace oficial de vista previa. La web municipal documenta la fecha 2025-01-21 para la publicación del alumbrado. Las ordenanzas no muestran fechas. Todas las filas nuevas permanecen `pendiente` de clasificación.

La sede [de Municipios del Bierzo Alto](https://bierzoalto.sedelectronica.es/board/) fue comprobada como posible espejo: se identifica como sede de la Mancomunidad y su tablón muestra publicaciones de esta, incluida una ordenanza de la Mancomunidad. No es un tablón municipal dedicado a Torre del Bierzo y no se mezcló con la captura. No se halló un archivo histórico expuesto en la web municipal; la lista de la sede Gestiona es el listado accesible capturado. El BOP de León y la plataforma de contratación son servicios generales separados, no fuentes municipales dedicadas, por lo que no se incorporaron.

## Planeamiento / proyectos

La portada municipal presenta [Planeamiento Urbanístico Municipal 2024](https://torredelbierzo.es/) y enlaza el [directorio de planeamiento de la sede](https://torredelbierzo.sedelectronica.es/transparency/5329d8f4-fbae-4a2b-bb96-443cfa7c14b7/). El directorio muestra dos registros de Normas Urbanísticas Municipales: aprobación inicial con exposición hasta 2024-10-28 y un nuevo periodo de información pública hasta 2025-12-11. Se conserva el directorio como referencia documental; su HTML público no proporciona enlaces directos a los documentos ni geometrías. `proyectos.enabled` permanece activo para conservar estos registros, con `publication_ready: false` y coordenadas vacías. No se encontró un registro de licencias fiable.

## Evidencia local y validación

La captura está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Pruebas deterministas ejecutadas con el intérprete solicitado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_torre_del_bierzo
Ran 2 tests — OK
```

Las pruebas cubren las fechas explícitas y etiquetas del directorio de planeamiento y la lectura paginada de un tablón con un aviso no urbanístico.
