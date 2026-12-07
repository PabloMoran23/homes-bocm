# Alcaraz — INE 02008

## Fuentes oficiales verificadas

- [Tablón electrónico Sedipualba](https://alcaraz.sedipualba.es/tablondeanuncios/) — HTTP 200; enlazado desde la web municipal. El endpoint de anuncios publicados es [el archivo público](https://alcaraz.sedipualba.es/tablondeanuncios/default.aspx?pub=false), que devuelve un listado HTML de anuncios y enlaces de detalle.
- [RSS oficial del tablón](https://alcaraz.sedipualba.es/tablondeanuncios/tablon_rss.aspx) — HTTP 200; usado como complemento del listado para sumar avisos no presentes en el archivo HTML.
- [Web oficial de Alcaraz](https://alcaraz.es/) — navegación municipal enlaza el tablón de Sedipualba. Su página [Anuncios](https://alcaraz.es/anuncios/) solo mostró una entrada antigua (“Plan de empleo 2017”), y [Bandos](https://alcaraz.es/bandos/) se registra como portal municipal útil pero no presenta un listado adicional de documentos vigentes en la revisión.
- [Perfil de contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&idBp=KFL6VlPiK7cBPRBxZ4nJ%2Fg%3D%3D) enlazado oficialmente. Es un servicio de contratación separado y no se incorpora al tablón municipal.
- La web municipal incluye documentos con referencias al planeamiento vigente (Normas Subsidiarias aprobadas en 1994), pero no se verificó un feed oficial actualizado de expedientes de planeamiento. Por eso `proyectos.enabled=false`; la cobertura de proyectos no está afirmada.

## Captura y campos

El lector visita la portada pública del tablón, recorre el archivo de publicaciones (`pub=false`) siguiendo cualquier enlace de siguiente página que aparezca, y agrega el RSS oficial por unión deduplicada. Los detalles están enlazados como `anuncio.aspx?id=...`; en cada detalle se extraen los enlaces Sedipualba `documento.aspx` como adjuntos. Se conservan el ID de anuncio, título, URL fuente, adjuntos y fechas expresas de exposición (cuando aparecen como rango) o publicación RSS. El listado inspeccionado publica título y rango de fechas; no aporta categoría ni procedimiento en esa tabla. No se infieren fechas faltantes.

Durante la revisión, el archivo HTML devolvió 30 filas de avisos y el RSS devolvió 10 elementos (una coincidencia), para 39 anuncios únicos. No se han consultado el BOP provincial general ni contratación como fuentes para ampliar la captura. La paginación es seguida si el portal la expone como enlace «Siguiente»; un ciclo o error de página deja `truncated=true`. En la respuesta actual del archivo no se observó control de página; el estado `complete` solo refleja que el listado expuesto y el RSS se leyeron sin error.

## Validación local

## Captura local y validación

Captura en `evidence/` el 2026-12-06 mediante `municipio.anuncios_runner.update`: `status=ok`, 39 avisos únicos, `truncated=false`, estado `complete=true`. Se visitaron la portada del tablón, una página del archivo, el RSS y los 39 detalles públicos; la tabla aportó 30 registros, RSS 10 y uno estaba duplicado. Los 39 avisos tienen título y fecha de publicación/exposición inicial; el archivo aporta fecha final cuando se publica el rango. Los 39 detalles expusieron uno o más enlaces de documento. Categoría y procedimiento no aparecieron en los listados revisados.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alcaraz`: 3 pruebas pasaron, incluyendo un aviso de empleo (no urbanismo) y dos páginas enlazadas del archivo.
