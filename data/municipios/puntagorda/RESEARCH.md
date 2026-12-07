# Puntagorda: fuentes y cobertura

## Tablón y anuncios municipales

La captura usa tres superficies oficiales y las une por publicación/documento, conservando identificadores estables:

1. **Tablón vigente de la Sede Electrónica Gestiona**: <https://puntagorda.sedelectronica.es/board/>. El adaptador llama al lector común `municipio.gestiona_board.read_board`; en la captura del 2026-12-06 se recorrió una página, con 6 avisos, 0 clics de paginación y sin truncamiento. Categorías originales: `Urbanismo` (2) y `Anuncios` (4). Fechas explícitas: 2026-11-20, 2026-11-25, 2026-12-01 y 2026-12-03. La sede ofreció título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace `preview-document`; no ofreció fecha de fin en esos seis registros. Incluye avisos de asuntos distintos, entre ellos un anuncio de licitación, edictos y publicaciones de urbanismo.
2. **Archivo web municipal “Anuncios oficiales”**: <https://www.puntagorda.es/category/anuncios-oficiales/>. El índice tiene cinco páginas accesibles (1–5); se recorrieron todas y sus 42 publicaciones. Se visitaron 41 páginas de publicación para recoger descripciones y adjuntos, y se conservó como documento directo una publicación enlazada como PDF desde la última página. Todas las publicaciones tienen fecha explícita; rango observado: 2014-06-01 a 2025-03-11. Se guardó la categoría `Anuncios Oficiales`, las categorías de WordPress cuando existen y los enlaces de archivos PDF/documentos disponibles. Sin expediente o procedimiento en el índice cuando no se publican en el artículo.
3. **Índice municipal histórico de documentos**: <https://www.puntagorda.es/ayuntamiento/anuncios-oficiales/>. Una página estática expone 13 documentos con fecha y título en la mayoría; 11 se unieron a las publicaciones coincidentes del archivo web, conservando sus enlaces históricos como fuentes/adjuntos, y dos quedaron como publicaciones independientes. Una de ellas, “Bolsa de empleo para Plaza de Técnico Jurista”, no tiene fecha documentada y se conserva sin fecha. Los PDF históricos se alojan en `myafcms.shidix.com`, enlazado desde la web municipal.

La captura conjunta quedó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 50 avisos, 50 ID únicos, 49 fechas explícitas, estado `complete: true`, sin páginas fallidas ni límites alcanzados. Los 50 registros quedaron con `clase: pendiente` para clasificación posterior. Intervalo de fechas documentadas de la unión: 2014-06-01 a 2026-12-03. La captura conserva las fechas acreditadas por las fuentes; no se infieren fechas para las dos publicaciones sin fecha.

### Límites y fuentes relacionadas

- El tablón Gestiona expone publicaciones vigentes y no ofrece paginación adicional en la consulta capturada. La cobertura histórica observable procede del archivo municipal de WordPress, cuya página final es la 5, y de la página estática de documentos históricos. No se halló otro archivo municipal oficial dedicado; no se afirma cobertura anterior a lo publicado en esas páginas.
- El Boletín Oficial de la Provincia es un boletín general, no un espejo municipal dedicado, y queda fuera de esta captura. La sede enlaza el perfil del contratante/servicios de contratación, pero una plataforma de contratación separada no es un tablón municipal y queda fuera; los anuncios de contratación que sí aparecen en el tablón o archivo municipal sí se capturan.
- No se identificó un espejo del tablón alojado por el Cabildo. El portal turístico y las noticias generales municipales no son listados de anuncios oficiales.

## Planeamiento / proyectos

El feed fiable es el **Archivo de Planeamiento del Gobierno de Canarias**, filtrado en Puntagorda mediante la consulta oficial: <https://www3.gobiernodecanarias.org/aplicaciones/archivoplaneamientopt/pages/consulta/islaMunicipio.jsp?municipio=29&provincia=38>. La lista `Planeamiento general` presenta cuatro expedientes y enlaza cada ficha. La captura de proyectos se escribió en `evidence/proyectos.jsonl` con cuatro registros:

- 2007/1762, suspensión del PGO en el área de Los Cercados; aprobación 2008-07-22, BOC 2008-08-06.
- 2006/0260, PGO (adaptación a Directrices y PTET); aprobación 2010-10-01, BOC 2010-11-04.
- 2002/0069, PGO (adaptación básica); aprobación 2002-12-17, BOC 2003-04-29 y fecha normativa 2003-05-28.
- 1983/4002, Normas Subsidiarias; aprobación 1994-02-03, BOC y normativa 1994-05-09.

Las fechas y títulos se toman literalmente del índice oficial. SITCAN ofrece además el paquete FIP de la aprobación definitiva del PGO: <https://opendata.sitcan.es/dataset/planeamiento-urbanistico-de-puntagorda> y <https://opendata.sitcan.es/upload/planeamiento/fip/380295_e5e2566e47eb3c1335779dc2e4ad0537.zip>. El archivo de planeamiento es un inventario de instrumentos, no una fuente completa de obras municipales ni de ejecución. No se verificó un registro público fiable de licencias concedidas.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_puntagorda` ejecutó 5 pruebas correctamente. Cubren avisos no urbanísticos, navegación de páginas, fechas, enlaces, IDs y lectura del inventario de planeamiento.
