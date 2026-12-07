# Mendigorria: investigación de anuncios y proyectos

## Fuentes oficiales comprobadas

- Tablón electrónico y archivo/lista pública: https://sedeelectronica.mendigorria.es/tablondeanuncios/
- Portada de sede (muestra avisos recientes): https://sedeelectronica.mendigorria.es/default.aspx
- RSS oficial expuesto por el tablón: https://sedeelectronica.mendigorria.es/tablondeanuncios/tablon_rss.aspx
- Ejemplo de detalle y documentos de anuncio: https://sedeelectronica.mendigorria.es/tablondeanuncios/anuncio.aspx?id=27709
- Web municipal: https://www.mendigorria.eus/

La sede se identifica como Sedipualba y expone una lista de anuncios municipales, enlaces individuales, RSS y documentos. El lector recorre todos los registros listados, sus páginas siguientes cuando estén expuestas y visita cada detalle para extraer metadatos y adjuntos. El listado incluye avisos no urbanísticos, como vacunación antirrábica, junto con anuncios urbanísticos, empleo, normativa y hacienda; no se aplican filtros temáticos. El BON y las plataformas de contratación se excluyen porque son fuentes generales separadas. La sede enlaza Portal de Contratación de Navarra, pero no se toma como espejo dedicado del tablón.

## Captura de referencia

Captura local requerida mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`. La ejecución debe anotarse aquí con filas, páginas/detalles y estado de cobertura una vez realizada. Los campos de publicación y fin proceden del rango mostrado por el tablón; si un detalle o fila no da fecha, se deja vacía. La fecha del sello de tiempo se conserva en detalle descriptivo, no se interpreta como fecha de publicación si la fuente no la califica así.

## Proyectos

No se verificó una lista pública municipal independiente de instrumentos o proyectos urbanísticos con cobertura razonablemente completa. Se desactiva `proyectos`; los anuncios urbanísticos que aparezcan en el tablón se conservan en la captura general de anuncios. No hay feed de licencias verificado y tampoco se activa.

Ejecución de referencia (6 de diciembre de 2026): `anuncios_runner.update` terminó con `status=ok`, 16 filas y `truncated=false` (`evidence/anuncios_state.json`). Se visitó una página del índice (sin enlaces de siguiente página visibles) y 16 páginas de detalle; `clicks=0` refleja que el paginador del runner solo cuenta páginas adicionales del índice. Las fechas de publicación explícitas abarcan 2023-10-05 a 2026-11-09 y hay fecha fin en las 16 filas. Se extrajeron descripciones de detalle y enlaces de documentos de las 16. El RSS del tablón ofrece los mismos títulos/enlaces y fechas de publicación y se usó para corroborar el canal, no como una fuente distinta a unir. La vista «Obtener certificados de publicación» (`?pub=false`) es una opción de certificados, no un archivo histórico expreso; no se presume que contenga anuncios retirados. La cobertura reportada es de la lista pública completa expuesta, incluidas las publicaciones antiguas que siguen listadas. No se verificó un archivo adicional de anuncios retirados, por lo que la captura no afirma cubrir avisos borrados/retirados que la sede ya no expone.
