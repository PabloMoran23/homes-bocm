# Almudévar — investigación del adaptador

## Fuentes oficiales capturadas

- **Tablón de la Sede Electrónica Gestiona:** <https://almudevar.sedelectronica.es/board/>. El adaptador llama al lector común `municipio.gestiona_board.read_board`; conserva campos publicados por la sede y sigue la paginación Wicket. En la lectura verificada mostró 9 anuncios y no tenía botón «Mostrar más».
- **Tablón de anuncios municipal (sitio alojado por la Diputación Provincial de Huesca):** <https://www.xn--almudvar-f1a.es/tabl%C3%B3n-de-anuncios>. Lista Liferay distinta, con descripciones, fechas y adjuntos. Se siguió el enlace «Siguiente» por las páginas 1, 2, 3, 4, 5 y 6; se obtuvieron 115 entradas.
- **Archivo municipal de Ayudas y subvenciones:** <https://www.xn--almudvar-f1a.es/ayudas-y-subvenciones>. Es una lista pública municipal separada, con 11 fichas expuestas y sus enlaces de detalle. Se leyeron la página del archivo y las 11 páginas de detalle, incluidas descripciones completas y adjuntos.

Las tres fuentes se combinan sin filtro temático. Dos documentos enlazados coinciden entre Gestiona y el tablón municipal y se deduplican por el UUID oficial del documento; sus campos y enlaces se combinan. Las 11 publicaciones del archivo de ayudas se incluyen aunque algunas documenten programas de otras administraciones, porque están publicadas en la lista municipal oficial. No se consulta el BOP de Huesca general ni el servicio de contratación independiente: no son tablones municipales dedicados. Los documentos municipales enlazados desde las fuentes capturadas sí se conservan.

## Captura verificada

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`, el 2026-12-06:

- Gestiona: 9 avisos vigentes, 0 clics AJAX y lectura completa.
- Tablón municipal: 115 entradas en 6 páginas Liferay, lectura completa; sin límite ni bucle.
- Archivo de ayudas: 11 entradas y 11 páginas de detalle leídas; sin paginación adicional ni fallos.
- Unión deduplicada: 133 avisos. `anuncios_state.json` registra `complete: true` y 133 filas. Los registros nuevos quedan `clase: pendiente`.
- Fechas de publicación expresas: 120 avisos, entre `2021-04-13` y `2026-11-12`. No se inventan fechas de fin; las fuentes no ofrecieron fecha de fin para estos registros.
- Metadatos de la unión: 9 avisos con expediente, procedimiento y categoría de Gestiona; 17 con categoría, 80 con descripción, 111 con adjuntos/enlaces y 120 con fecha de publicación.
- No se detectaron fallos ni cobertura truncada.

La evidencia HTML preservada incluye `evidence/gestiona_board_first_page.html`, las páginas `evidence/municipal_board_page_1.html` … `page_6.html`, `evidence/subsidy_archive.html` y `evidence/subsidy_detail_01.html` … `subsidy_detail_11.html`. `evidence/capture_metadata.json`, `anuncios.jsonl` y `anuncios_state.json` registran URLs, recuentos y contenido capturado.

## Planeamiento, licencias y otros pasos

La página municipal de [Urbanismo](https://www.xn--almudvar-f1a.es/urbanismo1) explica el servicio y enlaza impresos de comunicación previa/licencia, pero no es un registro de expedientes de planeamiento ni de licencias concedidas. El [SIUa del Gobierno de Aragón](https://idearagon.aragon.es/SIUa/) es un visor/inventario regional; en la consulta revisada no se obtuvo un feed municipal completo, paginable y reproducible para Almudévar. Existe documentación oficial puntual de planeamiento, como el [acuerdo sobre la modificación aislada n.º 3 del PGOU](https://idearagon.aragon.es/inventarioSIUa/ConsultaDocumento?CODEXP=CPU-22%2F2018%2F103&FECHA=24%2F03%2F2021), pero un documento aislado no es un feed fiable de todos los proyectos/expedientes. Por ello `proyectos.enabled: false` y `licencias.enabled: false`.

`schedule.enabled` permanece desactivado; no se verificó un feed oficial de agenda de sesiones. `geocode.jitter_missing` se mantiene en `false`.
