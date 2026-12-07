# Cobeja: fuentes y cobertura

Captura verificada el **2026-12-06** mediante `municipio.anuncios_runner.update`, con salida en `evidence/`. El lector obtuvo **201 anuncios**, con IDs únicos, y el estado indica `complete: true` (`truncated: false`). La clasificación quedó en `pendiente`, como corresponde al flujo compartido.

## Fuentes de anuncios consultadas

| Fuente oficial | Lectura | Resultado |
| --- | --- | --- |
| [Tablón electrónico de Cobeja](https://cobeja.sedelectronica.es/board/) (Gestiona) | Lector compartido `municipio.gestiona_board.read_board`; primera página más dos solicitudes AJAX «Mostrar más» (3 páginas de listado en total). | 29 anuncios. Se conservaron título, expediente, procedimiento, categoría, descripción, fecha de publicación y URL `preview-document` cuando el tablón los daba. Los 29 tenían procedimiento, categoría, descripción y fecha de publicación; no se devolvieron fechas de fin ni enlaces adjuntos separados en las filas. |
| [Bandos Municipales del Ayuntamiento](https://www.aytocobeja.es/index.php/el-ayuntamiento/bandos-municipales) | Página pública dedicada; se comprobó su listado completo y la ausencia de controles de página/siguiente. | 26 anuncios y 26 PDF adjuntos. Tres fechas explícitas en títulos se guardan como `fecha_documentada` (no se infiere que sean publicación): `2012-07-20`, `2012-08-06` y `2012-08-31`. La categoría «Bandos Municipales» se conserva desde el listado; no se publica procedimiento ni descripción por elemento. |
| [Ofertas de Empleo del Ayuntamiento](https://www.aytocobeja.es/index.php/el-ayuntamiento/ofertas-de-empleo) | Listado oficial paginado; se recorrieron las cinco páginas, incluida la última página parcial (4 enlaces de página siguiente). | 146 anuncios y 130 con PDF adjuntos. Cinco fechas explícitas en títulos se guardan como `fecha_documentada` (no se infiere que sean publicación): `2016-12-14`, `2017-01-26`, `2017-06-21`, `2017-09-06` y `2021-12-01`. Se conserva la categoría «Ofertas de Empleo» del listado; no hay procedimiento ni descripción por elemento. |

La sede muestra también una vista de inicio en [info.0](https://cobeja.sedelectronica.es/info.0), que enlaza al mismo tablón y enseña una selección; no se capturó como un cuarto origen porque duplicaría el listado. Se revisó el [Tablón de anuncios del sitio municipal](https://www.aytocobeja.es/index.php/el-ayuntamiento/deportes/tablon-de-anuncios), que devuelve una página pública pero no expone registros de anuncios; su contenido es una página estática de la sección de deportes. La sección de sede llamada «Archivo» es un servicio de archivo/tramitación, no un archivo público de anuncios. El sitio municipal no ofrece paginación en su página de Bandos Municipales. No se encontró un archivo histórico adicional del tablón Gestiona.

Las fechas de publicación del tablón Gestiona cubrieron `2025-01-14`–`2026-12-03`; los 29 anuncios tenían fecha, categoría, procedimiento y descripción. En los archivos del sitio municipal, las fechas se incluyen solo cuando aparecen explícitamente en el título y se guardan como `fecha_documentada`, sin atribuirles un significado temporal que la página no indique. La captura de las tres fuentes no aplica filtros temáticos. Los listados contienen materias variadas; por ejemplo, empleo, padrones, licitación, subvenciones, seguridad, urbanismo y servicios municipales.

Los anuncios Gestiona enlazan la vista oficial del documento en `preview-document`. En una comprobación puntual, una vista de documento devolvió HTTP 500; por tanto, quedan sin verificar los documentos internos y adjuntos que esa vista pudiera ofrecer. La fila y su URL pública se conservan. Los PDF enlazados directamente desde Bandos y Ofertas de Empleo sí se guardaron como `adjuntos`. El `complete` del estado acredita que se terminó la paginación de los listados, no la lectura de los documentos individuales.

El [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) es una fuente provincial general; no se incorpora como feed, según el alcance municipal definido. Las páginas de [Actualidad Municipal](https://www.aytocobeja.es/index.php/el-ayuntamiento/actualidad-municipal) y del perfil de contratante son páginas distintas (noticias generales y contratación, respectivamente), no tablones municipales adicionales; no se incorporan como fuentes de anuncios. Los anuncios que el Ayuntamiento publica en las páginas dedicadas arriba sí quedan capturados.

## Planeamiento y otros feeds

La sección municipal [Urbanismo](https://www.aytocobeja.es/index.php/el-ayuntamiento/urbanismo) ofrece la página histórica de [Normas Subsidiarias](https://www.aytocobeja.es/index.php/el-ayuntamiento/urbanismo/normas-subsidiarias), con enlaces a memoria y planos, pero no presenta un inventario actual de expedientes, modificaciones o publicaciones de planeamiento que pueda tratarse como feed fiable. Por eso `proyectos.enabled` permanece en `false`; las Normas Subsidiarias son una referencia documental estática y no se convierten en anuncios ni en proyectos actuales. `licencias.enabled` y `schedule.enabled` también quedan en `false`; no se verificó un registro público de licencias ni una programación de capturas. `geocode.jitter_missing` se fija en `false`.

## Evidencia local y validación

- `evidence/anuncios.jsonl`: 201 filas capturadas (29 Gestiona, 26 Bandos Municipales, 146 Ofertas de Empleo).
- `evidence/anuncios_state.json`: `complete: true`, 201 filas y 6 solicitudes de paginación (2 AJAX Gestiona y 4 páginas Joomla).
- Páginas/listados visitados: 3 del tablón (primera + 2 páginas AJAX), 1 de Bandos (26 tarjetas, sin página siguiente) y 5 de Ofertas de Empleo.
- Validación: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cobeja` — 3 pruebas aprobadas. Incluye un bando no urbanístico, preservación de adjunto/fecha explícita y recorrido paginado de dos páginas.
