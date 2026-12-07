# Catadau: fuentes de anuncios y cobertura

## Fuentes oficiales capturadas

- **Tablón electrónico vigente:** [https://catadau.sede.dival.es/tablondeanuncios/](https://catadau.sede.dival.es/tablondeanuncios/). La sede municipal identifica a AJUNTAMENT DE CATADAU (P4609500F). La vista pública «Anuncios publicados» lista los avisos expuestos, con filtro predeterminado «Todas las áreas».
- **Histórico oficial de retirados:** [https://catadau.sede.dival.es/tablondeanuncios/default.aspx?pub=false](https://catadau.sede.dival.es/tablondeanuncios/default.aspx?pub=false). El selector público anuncia nueve páginas («Página 1 de 9» a «Página 9 de 9»); se leyeron todas mediante el postback de solo lectura del selector ASP.NET.
- **Espejo RSS del tablón:** [https://catadau.sede.dival.es/tablondeanuncios/tablon_rss.aspx](https://catadau.sede.dival.es/tablondeanuncios/tablon_rss.aspx). Devuelve los avisos vigentes; se une con el listado y se deduplica por URL oficial del anuncio.
- Cada aviso enlaza su ficha pública `https://catadau.sede.dival.es/tablondeanuncios/anuncio.aspx?id=…`; las fichas exponen el código de anuncio, documentos adjuntos, fecha de exposición y sello de tiempo. Los adjuntos tienen enlaces públicos `documento.aspx`.

No se encontró otra lista municipal de edictos expuesta por la sede. La opción «Obtener certificados de publicación» (`?pub=false`) es precisamente el histórico público de retirados, no un servicio externo. El área «Administración General» figura como única opción además de «Todas las áreas»; no hay categoría ni procedimiento individual en las fichas consultadas. La descripción de ficha estaba vacía en los registros capturados.

## Captura en vivo

Captura solicitada con `municipio.anuncios_runner.update` y `manifest._output_dir` establecido en `evidence/` el 2026-12-06. Resultado: `status=ok`, `complete=true`, `truncated=false`, 262 avisos únicos pendientes de clasificación, y ocho transiciones de página del archivo. Se visitaron 273 páginas/respuestas: una lista vigente, nueve páginas del histórico, el RSS y 262 fichas individuales. No se descargaron los documentos; se guardaron sus enlaces públicos en cada registro.

- Lista vigente: 14 filas; el RSS devolvió los mismos avisos y no añadió duplicados.
- Histórico: 256 filas distribuidas en nueve páginas; ocho coincidían con avisos que aún estaban vigentes. La unión final contiene 262 avisos, de los que 248 proceden únicamente del histórico.
- Fechas de publicación/exposición inicial documentadas: 2022-03-11 a 2026-12-04. Fechas de retirada previstas documentadas: 2022-03-24 a 2027-12-31. Las 262 fichas exponen código y fecha de sello; los registros contienen 474 enlaces a adjuntos. Las fechas de sello conservan su fecha ISO y, cuando se publica, su hora local sin añadir zona horaria.
- El tablón no facilita por aviso expediente, descripción, categoría ni procedimiento. No se asignaron valores inferidos. Los registros conservan título, URL de aviso, fechas, código y URL/título de adjuntos disponibles.
- El contenido de la captura y el estado reproducible están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La respuesta del archivo mostró nueve páginas y se recorrieron todas; el aviso más antiguo del conjunto recuperado está fechado en 2022-03-11. No hubo páginas fallidas, bucles ni límites alcanzados.

## Fuentes relacionadas y límites de alcance

- El [Portal de Transparencia de Catadau](https://transparencia.catadau.org/) contiene documentos institucionales y un archivo de normativa y planeamiento, incluidos las Normas Subsidiarias y sus modificaciones. Es un archivo documental, no una lista fiable de expedientes urbanísticos en curso; por eso `proyectos.enabled` permanece en `false`. Referencia de planeamiento: [sección Normativa y planificación del portal](https://transparencia.catadau.org/).
- Un anuncio singular de Catadau se publica también en el [BOP de València, anuncio 2024/11973](https://bop.dival.es/bop/downloads?anuncioNumReg=2024%2F11973&lang=es), sobre aprobación definitiva de una modificación puntual del plan parcial. El BOP es el boletín provincial general, no un espejo municipal dedicado ni un archivo del tablón, así que no se incorpora como segundo feed de anuncios.
- La sede enlaza su portal de transparencia desde la portada. No se añadió un servicio de contratación independiente: está fuera del alcance del tablón municipal.

No se encontró un feed municipal estructurado de planeamiento en curso con expedientes y estados que permita producir una salida fiable de proyectos. El archivo documental de transparencia y la publicación puntual en el BOP quedan como referencias útiles, separadas de la captura general de anuncios.
