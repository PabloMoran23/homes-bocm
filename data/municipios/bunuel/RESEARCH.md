# Buñuel: fuentes municipales

Consulta realizada el 2026-12-06 mediante acceso público de solo lectura.

## Tablón municipal

- Tablón oficial de avisos publicados: https://sedeelectronica.bunuel.es/tablondeanuncios/default.aspx
- Histórico oficial de anuncios retirados: https://sedeelectronica.bunuel.es/tablondeanuncios/default.aspx?pub=false
- Ficha pública de cada anuncio y sus documentos: https://sedeelectronica.bunuel.es/tablondeanuncios/anuncio.aspx?id=29049 (el identificador cambia por anuncio).
- RSS oficial del mismo tablón: https://sedeelectronica.bunuel.es/tablondeanuncios/tablon_rss.aspx
- En la portada de la sede, “Ver todos los anuncios” enlaza al listado oficial. La sede ofrece la sección de publicados y el histórico retirado, con filtros por año y área y selector de páginas. El lector pagina mediante el formulario público de la sede, sin aplicar filtros.
- La web municipal expone su sección Tablón en https://www.bunuel.es/actualidad/tablon/; actualmente redirige a la portada de la sede. “ANUNCIOS OFICIALES – Publicaciones en Sede-e” (https://www.bunuel.es/anuncios-oficiales-publicaciones-en-sede-e/) es una página informativa, no otro listado exhaustivo. El RSS muestra los anuncios recientes del mismo tablón; no añade un archivo independiente. Por eso se captura la unión de publicados e histórico desde la sede y no se suma la sección editorial Noticias.
- La sede también enlaza el Portal de Contratación de Navarra y la Plataforma de Contratación del Sector Público. Son servicios separados, no espejos dedicados del tablón municipal, y quedan fuera de esta captura. El BON general también queda fuera; los anuncios municipales que la sede incluye sí se capturan desde el tablón.

### Captura en vivo

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Resultado: **587 anuncios**, **21 páginas de listados** (2 de publicados y 19 del histórico), **587 fichas de detalle consultadas**, 587 IDs únicos y **sin páginas ni fichas fallidas** (`truncated: false`, `complete: true`). De ellos, 43 estaban publicados y 544 figuraban en el histórico de retirados. No se aplicaron límites de categoría, tema o fecha.

Cada ficha expone título, ID de anuncio, vínculo de detalle, documentos adjuntos, intervalo de exposición y sello de tiempo. Los 587 registros tienen ambas fechas del intervalo y sello de tiempo. Los intervalos observados abarcan desde 2023-02-02 hasta 2026-12-01 para el inicio y hasta 2027-12-31 para el fin; los sellos abarcan desde 2023-02-02T10:03:00 hasta 2026-12-01T10:12:00. El lector guarda el intervalo con campos de exposición, no lo presenta como fecha de publicación. La página no asigna categoría ni procedimiento a cada fila; el selector enumera Acuerdos y resoluciones municipales, Bando, Convocatorias y concursos, Edictos, Empleo público, Otras AAPP – Gobierno de Navarra, Otras AAPP – Otros y Otros, pero no asocia esas opciones a los anuncios en la ficha pública. Por tanto esos campos no se inventan. Tampoco se inventan descripciones o expedientes ausentes.

El RSS verificado respondió con 20 elementos recientes, que son un subconjunto del tablón (incluye el anuncio 29049 ya capturado). No se necesita para completar el listado paginado. Se guardó la respuesta en `evidence/tablon_rss.xml`.

Las páginas de listado y detalle se preservaron en `evidence/` como `active_page_*.html`, `retired_page_*.html` y `notice_<id>.html`. `evidence/capture_summary.json`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` documentan el conteo y el resultado. No hay brecha observada en las páginas públicas recorridas.

## Planeamiento

Navarra publica el inventario oficial de planeamiento urbanístico municipal vigente mediante el conjunto IDENA: https://datos.gob.es/es/catalogo/a15002917-inventario-de-planeamiento-urbanistico-municipal-vigente1. Su distribución cartográfica descargable es https://idena.navarra.es/descargas/INFOTU_Pol_PlanUrbMun.zip. La ficha de datos declara que contiene los instrumentos vigentes por municipio y sus publicaciones definitivas en el BON.

La tabla consultada contiene un registro para Buñuel, instrumento “Plan Municipal”, feature 3600002, insertado en el inventario el 31/12/2025. Enlaza a la ficha SIUN https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumento/16199 y a la publicación oficial https://www.navarra.es/home_es/Actualidad/BON/Boletines/2011/47/Anuncio-7/. El adaptador conserva el registro vigente como salida de proyectos, sin tratar la inserción del inventario como fecha de aprobación y sin inferir coordenadas o geometría de un polígono municipal.

Cobertura: la salida de proyectos representa el instrumento municipal vigente; no es un inventario de obras, licencias ni expedientes en tramitación. El inventario oficial no presenta un feed de esos elementos. Licencias y agenda siguen desactivadas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bunuel` ejecutó 3 pruebas y terminó correctamente. Incluyen un bando no urbanístico, paginación entre varias páginas, inclusión del archivo retirado y lectura determinista del registro de planeamiento.
