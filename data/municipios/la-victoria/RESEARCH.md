# La Victoria: fuentes municipales

## Tablón de anuncios

Fuente principal verificada: [Tablón de edictos de la Sede Electrónica](https://sede.eprinsa.es/victoria/tablon-de-edictos). La ordenanza municipal sobre administración electrónica y los anuncios municipales publicados en el BOP identifican esta sede como el tablón electrónico oficial de La Victoria.

La sede responde HTTP 200 a la lista vigente y a `?caducados=true`, pero ambos HTML son solo el armazón JavaScript de Eprinsa: no contienen registros, enlaces a edictos ni un estado que pruebe que la lista está vacía. Se guardaron las respuestas en `evidence/board-current.html` y `evidence/board-archive.html`. Por tanto, la lectura del tablón Eprinsa queda como una brecha y la captura se marca `complete: false`; no se interpreta la respuesta vacía como un tablón vacío.

Se verificó una alternativa oficial y dedicada: la sección [Tablón del Ayuntamiento](https://lavictoria.es/ayuntamiento/ayuntamiento-tablon-ayuntamiento-tablon/), que expone el archivo municipal y el feed público de WordPress de la categoría `Tablón`. La página presenta avisos de empleo, bandos, actividades, ayudas, urbanismo y otros asuntos municipales. El endpoint de categorías confirma `Tablón` (`id=117`, `count=450`):

- [Categoría Tablón en la API pública municipal](https://lavictoria.es/wp-json/wp/v2/categories?slug=tablon)
- [Feed paginado de entradas del Tablón](https://lavictoria.es/wp-json/wp/v2/posts?categories=117&per_page=100&page=1&_embed=wp%3Aterm)
- [Archivo municipal, página 2](https://lavictoria.es/ayuntamiento/ayuntamiento-tablon-ayuntamiento-tablon/page/2/)
- [Solicitudes, ordenanzas y bandos](https://lavictoria.es/ayuntamiento/ayuntamiento-tablon-ayuntamiento-documentos/)
- [Subvenciones, ayudas y noticias](https://lavictoria.es/ayuntamiento/ayuntamiento-tablon-ayuntamiento-subvenciones/)

La API devolvió `X-WP-Total: 450` y `X-WP-TotalPages: 5`; se recorrieron sus cinco páginas de 100, 100, 100, 100 y 50 entradas. Además, se leyó el listado oficial separado [Bandos](https://lavictoria.es/ayuntamiento/ayuntamiento-tablon-ayuntamiento-documentos/), que declara una relación de bandos publicados en la web y el tablón. Sus documentos/artículos que no estaban duplicados en la categoría Tablón añadieron 55 avisos. La captura en `evidence/anuncios.jsonl` contiene 505 avisos deduplicados por ID de post o URL de documento. El rango de fechas explícitas es 2015-07-08 a 2026-11-16; 501/505 avisos tienen fecha, 422 descripción y 89 incluyen al menos un adjunto (139 enlaces a ficheros en total). La API proporciona título, URL de cada entrada, fecha de publicación, contenido y categorías municipales originales; no se expone un campo estructurado de expediente o procedimiento en el feed. Las entradas nuevas siguen con `clase: pendiente`.

La lista Eprinsa y el archivo municipal son fuentes municipales específicas, no el BOP general ni la plataforma independiente de contratación. La ausencia de filas parseables en Eprinsa deja una brecha de cobertura para edictos que pudieran estar publicados allí sin réplica en la web municipal; se conserva el aviso en el estado de captura. El BOP Córdoba es una fuente útil para consultar publicaciones provinciales, pero queda fuera de esta captura por ser el boletín provincial general.

## Planeamiento y proyectos

El portal municipal ofrece algunos documentos y publicaciones relacionados con urbanismo, incluidos posts etiquetados `Urbanismo` dentro del tablón y el [Plan Municipal contra el Cambio Climático](https://transparencia.lavictoria.es/wp-content/uploads/2026/10/PLAN-MUNICIPAL-CONTRA-EL-CAMBIO-CLIMATICO-LA-VICTORTIA.pdf). El portal [municipal de transparencia](https://transparencia.lavictoria.es/) no presenta un inventario verificable de actuaciones urbanísticas, proyectos de obra o expedientes de planeamiento con seguimiento. Los posts urbanísticos del tablón son avisos/publicaciones, no un feed fiable de proyectos. Por eso `proyectos.enabled: false`; no se generó una salida de proyectos a partir de anuncios. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` quedan desactivados/false.

## Verificación y límites

- Captura en vivo mediante `municipio.anuncios_runner.update`, con `manifest._output_dir = evidence/`: 505 avisos; estado `complete: false` por la lista Eprinsa no parseable.
- Páginas de lista leídas por la ejecución: tablón Eprinsa vigente y su filtro de caducados (ambas shell sin filas), endpoint de categoría Tablón, cinco páginas del feed WordPress y la página oficial de bandos. Se guardaron respuestas del tablón, del sitio municipal, de las cinco páginas API y el JSONL/estado resultante bajo `evidence/`.
- Metadatos de fecha: 501/505; mínimo 2015-07-08, máximo 2026-11-16. Categorías: todas las categorías WordPress originales, incluidas `Urbanismo`, `Empleo`, `Bandos`, `Hacienda`, `Cultura` y demás; sin filtros temáticos. Procedimiento/expediente estructurado: ninguno expuesto por los feeds. Adjuntos: 139 enlaces de 89 entradas.
- Las páginas de archivo visibles del propio sitio se guardaron como evidencia en sus páginas 1 y 2; el feed API confirmó y recorrió el archivo completo de 450 registros. La aplicación Eprinsa no expone en su HTML público las páginas ni anuncios actuales/archivados. No se usó acceso autenticado ni se escribió en sitios externos.
- El BOP provincial puede consultarse en [BOP Córdoba](https://bop.dipucordoba.es/); sus números y avisos generales no se incorporan a la captura municipal.
- Tests deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_victoria` (3 tests, OK). Incluyen una publicación no urbanística, metadatos/adjuntos, paginación, deduplicación y la condición parcial de la sede.
