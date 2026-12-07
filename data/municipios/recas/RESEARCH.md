# Recas: fuentes oficiales y cobertura

## Tablones y archivos consultados

- **Sede electrónica Sedipualba**: [tablón publicado](https://recas.sedipualba.es/tablondeanuncios/default.aspx) y [archivo público](https://recas.sedipualba.es/tablondeanuncios/default.aspx?pub=false). El listado publicado mostró 23 filas. El archivo anuncia un selector de 11 páginas; la página 1 mostró 30 filas. Se intentó avanzar mediante el postback público del selector, pero el servidor devolvió de nuevo la página 1. La lectura queda `truncated`; las otras 10 páginas del archivo Sedipualba no se pudieron recuperar.
- **RSS oficial del tablón**: [tablon_rss.aspx](https://recas.sedipualba.es/tablondeanuncios/tablon_rss.aspx). Expone 20 elementos; se revisó como índice alternativo, pero no sustituye al archivo paginado ni se sumó por duplicar anuncios del tablón.
- **Archivo del sitio municipal**: [Tablón de anuncios de recas.es](https://www.recas.es/tablon-de-anuncios). La página íntegra expone 118 enlaces de anuncios/documentos y no muestra paginación. Se incorporaron todos los enlaces encontrados, sin filtros por materia. Este archivo complementa los avisos recientes de la sede, con entradas históricas visibles desde 2017.

La captura viva produjo **171 registros**: 30 de la primera página del archivo Sedipualba, 23 del listado publicado y 118 entradas del archivo web municipal. La unión elimina IDs repetidos entre la lista publicada y el archivo Sedipualba. Se visitaron esas tres páginas públicas, las 53 páginas de detalle Sedipualba y tres páginas de aviso enlazadas desde el archivo web; el RSS se inspeccionó aparte. No se descargaron los adjuntos: se conservaron sus enlaces oficiales.

En los registros resultantes hay 111 fechas de publicación expresas (rango 2020-01-24 a 2026-12-04), 39 fechas de fin de exposición, 66 registros con fechas mencionadas en el título sin atribuirles semántica de publicación y 219 enlaces a adjuntos. Se extrajeron descripciones cuando estaban visibles (17 registros). Las páginas no proporcionaron campos explícitos de categoría ni procedimiento. La lista Sedipualba sí ofrece títulos, código numérico de anuncio, exposición desde/hasta, sello temporal y documentos; el archivo web municipal ofrece el texto del enlace, enlace al documento y fecha cuando aparece en el rótulo. Un enlace del archivo municipal está mal formado; se conservó el título y la URL del listado y se dejó indicado que no hay enlace documental disponible. Las fechas ausentes se dejan vacías.

La evidencia estructurada de la lectura real está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el estado indica `complete: false` por las páginas no accesibles del archivo de 11 páginas. Sedipualba y recas.es respondieron por HTTP 200 durante la investigación. No se obtuvo una lista vacía ni un rechazo del tablón: el fallo de cobertura es específicamente el cambio de página del archivo.

## Planeamiento

- **Fuente municipal**: [Urbanismo: Plan de Ordenación Municipal](https://www.recas.es/urbanismo). La página enlaza siete documentos del POM. El adaptador publica un registro del POM, conserva los enlaces y no inventa fechas ni geometría. Es una fuente verificable de planeamiento; `proyectos.enabled` permanece activo.
- **Licencias**: no se encontró un registro municipal público de licencias concedidas; `licencias.enabled: false`.

## Otras fuentes oficiales y límites de alcance

- El [Perfil del Contratante](https://recas.es/ayuntamiento/perfil-del-contratante) enlaza el servicio de contratación del Ayuntamiento. Es una plataforma de contratación separada, no un tablón municipal ni un archivo de edictos, por lo que no se incorpora a esta captura.
- El [BOP de Toledo](https://bop.diputoledo.es/) publica el boletín provincial general. No se encontró un tablón o archivo de ediciones dedicado exclusivamente a Recas; ese boletín general queda fuera de la captura municipal.
- La portada de la sede enlaza además con el [Tablón electrónico de anuncios](https://recas.sedipualba.es/tablondeanuncios/default.aspx), el [RSS](https://recas.sedipualba.es/tablondeanuncios/tablon_rss.aspx) y el servicio de contratación. Los dos primeros están tratados arriba; el feed de contratación permanece separado.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_recas` ejecutó 4 pruebas correctamente. Cubren avisos no urbanísticos, fechas explícitas, un listado paginado de dos páginas con deduplicación, documentos adjuntos y el archivo del sitio municipal.
