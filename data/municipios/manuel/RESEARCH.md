# Manuel — fuentes municipales

## Anuncios oficiales

Fuente principal: [Tauler d'anuncis de la Seu Electrònica de Manuel](https://manuel.sede.dival.es/tablondeanuncios/default.aspx), alojado en la plataforma oficial Sedipualba de la Diputació de València. El portal enlaza esta misma lista como “Tauler d'Anuncis Electrònic”. Se consultaron todas las entradas, sin filtros por materia, categoría ni fecha.

Fuentes públicas adicionales del mismo tablón:

- [RSS oficial](https://manuel.sede.dival.es/tablondeanuncios/tablon_rss.aspx) — 20 entradas recientes en la captura; se unieron y deduplicaron con las listas HTML.
- [Archivo público](https://manuel.sede.dival.es/tablondeanuncios/default.aspx?pub=false) — el selector oficial anunció 16 páginas. Se visitaron las 16 páginas y se obtuvieron 475 registros únicos (30 en la primera página).
- Se visitó la página de detalle oficial de cada aviso capturado para recuperar el código y los adjuntos.

La portada de la sede muestra las diez entradas recientes de la lista; el enlace “Mostra tots els anuncis” lleva a la lista completa de publicaciones vigentes. La opción “Obteniu certificats de publicació” lleva al archivo paginado `pub=false`. La captura combina los 27 registros de la lista vigente, los 20 del RSS y los 475 del archivo. RSS y listas se deduplican por el identificador de anuncio de Sedipualba; el RSS coincide con registros de la lista vigente. En esta lectura la lista vigente y el archivo no se solaparon. La navegación del archivo conserva ViewState y sesión mediante el postback público del selector; no se usa el parámetro `?page=N`.

El tablón capturado es un mirror dedicado al municipio, aunque lo aloje la Diputació de València. No se incorpora el BOP provincial general ni la Plataforma de Contratación del Sector Público enlazada desde la sede: son servicios generales separados, no espejos dedicados del tablón municipal. La sección “Avisos” de la portada municipal contiene tarjetas informativas/editoriales y no expone otra lista oficial de edictos ni un archivo de publicaciones.

## Resultado de captura en vivo

Ejecución el 2026-12-06 con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`:

- Estado `ok`, 502 avisos únicos, `truncated=false` y `complete=true`.
- 520 peticiones/páginas visitadas: lista vigente (1), RSS (1), archivo (16 páginas) y detalles (502).
- 502/502 avisos tienen fecha de publicación y fecha de fin documentadas por las listas: publicación de 2022-03-08 a 2026-12-03; fin de exposición de 2022-03-29 a 2027-12-31.
- 502/502 detalles aportan código de anuncio y sello temporal. Se capturaron 547 enlaces de adjuntos en 502 avisos.
- Las páginas no exponen categoría o procedimiento individual por aviso, expediente ni descripción en los campos de listado/detalle consultados. Esos valores quedan vacíos; se conserva el código, título, URL, fechas y adjuntos que sí ofrece la sede.
- La captura está en `evidence/anuncios.jsonl` y su estado en `evidence/anuncios_state.json`. Todos los registros nuevos quedaron `clase: pendiente` para la clasificación compartida posterior.
- No se detectaron páginas fallidas, límites ni ciclos durante esta lectura.

## Planeamiento y otros feeds

No se encontró un inventario municipal fiable y consultable de proyectos o instrumentos urbanísticos separado del tablón. Las publicaciones urbanísticas que aparezcan en el tablón se conservan como anuncios; no se convierten en un inventario de proyectos. Por ello `proyectos.enabled=false`. No se verificó un registro público completo de licencias concedidas (`licencias.enabled=false`). No se configuró calendario de sesiones (`schedule.enabled=false`).

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_manuel` — 3 pruebas correctas. Cubren extracción de fechas, captura de un aviso no urbanístico, recorrido de una segunda página de archivo, unión/deduplicación y rechazo de un host no oficial.
