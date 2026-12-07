# El Hoyo de Pinares: fuentes municipales

Verificación realizada el **2026-12-06** mediante acceso público de solo lectura.

## Anuncios

La web municipal enlaza la sede electrónica en <https://www.elhoyodepinares.es/>. Su tablón oficial está en <https://elhoyodepinares.sedelectronica.es/board/> y se captura completo con el lector compartido Gestiona. Se visitó una página del tablón: devolvió dos anuncios vigentes, sin botón de páginas adicionales (`clicks: 0`, `truncated: false`). No se aplicaron filtros por contenido.

Los dos registros publicados en el tablón mostraban:

| Título | Publicación | Expediente | Procedimiento | Categoría | Descripción |
| --- | --- | --- | --- | --- | --- |
| 9.1 ANUNCIO APROBACIÓN BOP PROVISIONAL | 2026-11-13 | 165/2026 | Procedimiento Genérico | Ordenanzas y reglamentos | MODIFICACIÓN PROVISIONAL TASA DE BASURAS |
| 9.1 ANUNCIO PROVISIONAL BOP | 2026-11-13 | 166/2026 | Procedimiento Genérico | Ordenanzas y reglamentos | MODIFICACIÓN PROVISIONAL TASA DE AGUA POTABLE. |

Cada fila tiene enlace oficial a su documento en la sede; el tablón no ofrece fechas de fin. La captura quedó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` (2 filas; completa). La prueba automatizada usa avisos de más de una página e incluye empleo público para comprobar que la captura no se limita a urbanismo.

En la página actual del tablón no se encontró acceso a un archivo histórico público. El lector compartido expone el tablón vigente completo. No se halló un segundo tablón municipal o réplica oficial dedicada. La página municipal de Urbanismo enlaza el archivo de planeamiento de Castilla y León, que se usa para la salida de proyectos descrita abajo, no como archivo de anuncios.

Enlaces de información municipal revisados: <https://www.elhoyodepinares.es/ayuntamiento/urbanismo/>, <https://www.elhoyodepinares.es/ayuntamiento/formacion-y-empleo/>, <https://www.elhoyodepinares.es/ayuntamiento/ordenanzas/>, <https://www.elhoyodepinares.es/portal-de-transparencia/> y <https://www.elhoyodepinares.es/perfil-del-contratante/>. Las páginas de empleo, ordenanzas y transparencia enlazan información o documentos pero no exponen tablones adicionales. El perfil del contratante remite a la Plataforma de Contratación del Sector Público, un servicio separado; no se suma al tablón municipal. El Boletín Oficial de la Provincia de Ávila <https://www.diputacionavila.es/bops/> es general y queda fuera de esta captura.

## Proyectos y planeamiento

La página municipal de Urbanismo enlaza el [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=05&municipio=102), un inventario oficial por municipio con publicaciones, acuerdos e instrumentos. Se visitó el listado municipal de una página y se obtuvieron cinco documentos, todos con fechas explícitas de publicación y acuerdo:

| Instrumento | Publicación | Acuerdo | Documento |
| --- | --- | --- | --- |
| Normas Subsidiarias de Planeamiento Municipal (NS) | 1998-05-14 | 1998-02-26 | <https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=276921> |
| Plan Parcial nº 1: Sector Visovatisa (PP) | 2003-05-19 | 2002-12-27 | <https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=281051> |
| Modificaciones de las NN. SS. y ampliación de casco urbano (NS) | 2003-01-22 | 2000-10-28 | <https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=283742> |
| Modificación puntual de las NN. SS., calle Eloy Gonzalo-Gran Capitán (NS) | 2015-02-17 | 2015-01-30 | <https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=291604> |
| Proyecto de Normalización mediante Actuaciones Aisladas (PN) | 2023-07-06 | 2023-06-29 | <https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=05&municipio=102> |

El registro de 2023 indica expresamente “No hay documentos”; su enlace estable apunta al listado oficial. La consulta del inventario vigente no activó “Mostrar históricos”; por tanto, la salida cubre el inventario vigente que el Ayuntamiento enlaza, no los documentos históricos ocultos por esa opción. El resultado capturado está en `evidence/proyectos.jsonl` (5 filas).

## Cobertura y estado

- Anuncios: captura efectiva con **2 avisos**; una página consultada, cero clics de paginación, `truncated: false`.
- Proyectos: inventario oficial con **5 documentos**; una página consultada.
- Licencias: desactivadas porque no se encontró un registro público fiable de licencias concedidas.
- Calendario: desactivado; no se verificó un feed municipal independiente.
- Geocodificación: `jitter_missing: false`.
- No se identificaron fallos de lectura en las fuentes capturadas.
