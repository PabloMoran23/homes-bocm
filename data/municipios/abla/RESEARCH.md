# Investigación municipal: Abla

Captura investigada el 6 de diciembre de 2026. INE `04001`; Almería, Andalucía.

## Fuentes de anuncios

- **Tablón municipal de la Sede Electrónica Gestiona:** <https://ayuntamientodeabla.sedelectronica.es/board/>. Es el tablón público enlazado desde la sede del Ayuntamiento. Se usa el lector común `municipio.gestiona_board.read_board`; conserva ID del documento, expediente, título, descripción, procedimiento, categoría y fecha de publicación cuando aparecen.
- **Tablón municipal dedicado de la Red Provincial de Almería (Dipalme):** [índice de anuncios actuales de Abla](https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/VporEntidadCategoria?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento%20de%20Abla&Id=04001). La documentación de la Diputación describe la vista por entidad con hasta 5.000 registros y su vista histórica por entidad en la [guía de consultas del tablón](https://www.dipalme.org/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=5B4D5ACCE8847FA4C1256CEC002F04FB&p=dipalme). El adaptador sigue todas las páginas de la vista expandida y visita las fichas para obtener las fechas publicadas, el procedimiento y los adjuntos disponibles.
- **Archivo histórico dedicado de Abla:** [vista histórica por entidad](https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/VporEntidadCategoria/?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento%20de%20Abla&Id=04001). La consulta directa fue rechazada por el control de acceso de Dipalme (respuesta `Request Rejected`, HTTP 200); se conservó el cuerpo en `evidence/dipalme_archive_response.html`. El adaptador marca la unión como truncada para no presentar una captura parcial como completa. La guía oficial sí confirma la existencia de histórico por entidad; no se encontró una ruta pública alternativa accesible para el histórico de Abla.
- La página municipal de Abla en Dipalme y la sección de Abla en el portal de Almería también identifican el tablón de la entidad. La capa CMS que muestra esas páginas responde con un reto anti automatización; se usan las vistas de base de datos documentadas por la propia Diputación, que sí son accesibles para el listado actual.

No se incluyen el BOPA general, el tablón general provincial ni el perfil de contratación independiente. El sitio de la sede enlaza el [Perfil de contratante](https://contrataciondelestado.es), pero ese servicio no es el tablón municipal. Se anotan como enlaces útiles, fuera del alcance de esta captura.

## Captura de evidencia

La ejecución solicitada de `municipio.anuncios_runner.update` se hizo con `manifest._output_dir` apuntando a `evidence/`. El resultado escribió 43 avisos pendientes de clasificación: 7 del tablón Gestiona y 36 registros únicos de la vista actual de Dipalme. Los dos listados se combinaron sin filtrar por materia y se deduplicaron por título, expediente y fecha cuando coincidían.

- Gestiona: una página pública, 7 anuncios; no apareció botón de más resultados. Fechas de publicación desde `2025-03-20` hasta `2026-12-04`.
- Dipalme: 2 páginas de índice expandidas, 37 apariciones de enlace a ficha y 36 fichas únicas (la página final vuelve a enlazar el mismo registro al repetir su enlace `Next`). Se consultaron las 36 fichas; no hubo fallos de detalle. Fechas explícitas normalizadas desde `2005-07-29` hasta `2026-11-23`.
- Unión escrita: 43 registros, todos con fecha y categoría; 15 conservan procedimiento/categoría de procedimiento, 12 tienen adjuntos enlazados y 7 descripciones. Los campos ausentes no se completan por inferencia. Las categorías de Dipalme incluyen empleo público, tasas, impuestos, precios públicos, prestación compensatoria, normas y planeamiento/territorio; el tablón Gestiona incluye bandos y otros anuncios. Se conserva la categoría original publicada y la clasificación compartida queda `pendiente`.
- Estado del runner: `status: ok`, `rows: 43`, `truncated: true` y `complete: false` por el archivo histórico rechazado. No hubo filtro de palabras, temas o fechas.

Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/capture_meta.json`, páginas HTML de ambos listados, respuesta del archivo histórico y página de Gestiona. Los detalles Dipalme quedan preservados como filas con sus URL originales y adjuntos en `anuncios.jsonl`.

## Planeamiento y otros flujos

La Junta dispone de la consulta oficial [SITUA / Registro de instrumentos urbanísticos](https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/planeamiento/paginas/registro-instrumentos-urbanisticos.html) y del [buscador de planeamiento](https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf). También hay publicaciones históricas del PGOU/NNSS de Abla en BOJA y en la vista municipal de Dipalme. No se verificó un feed actual de novedades o un inventario municipal exportable que permita generar el flujo normal de proyectos sin confundir avisos históricos con actividad vigente; por ello `proyectos.enabled: false`. La consulta SITUA y las publicaciones históricas son enlaces útiles para investigación posterior, no se pierden del alcance de anuncios cuando aparezcan en un tablón municipal.

`licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`. No se ha verificado un registro público de licencias, calendario de ejecución municipal ni geometría documental.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_abla` ejecutó 3 pruebas correctamente. Cubren un aviso no urbanístico, el parseo de la vista Dipalme y la paginación del lector Gestiona.
