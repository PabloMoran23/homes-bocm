# Montealegre del Castillo: fuentes y captura

## Tablón municipal

Fuente oficial principal: [Tablón de anuncios de la sede electrónica municipal](https://montealegredelcastillo.sedipualba.es/tablondeanuncios/default.aspx), alojado en Sedipualba. La portada municipal enlaza el tablón bajo «Tablón de Anuncios Electrónico». El propio tablón ofrece dos listados públicos: anuncios visibles (`default.aspx`) y el archivo público (`default.aspx?pub=false`), más su [RSS oficial](https://montealegredelcastillo.sedipualba.es/tablondeanuncios/tablon_rss.aspx). La consulta no requiere inicio de sesión.

El lector recorre la lista visible (2 páginas) y las 22 páginas del archivo mediante el selector ASP.NET de página, y une los resultados con RSS sin duplicar IDs. En cada entrada sigue el detalle y guarda los enlaces a documentos adjuntos. La captura de `municipio.anuncios_runner.update` se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Captura en vivo: 697 anuncios únicos; 22 cambios de página, 697 páginas de detalle consultadas y 20 elementos anunciados en RSS (incluidos en la unión). El estado fue `complete: true`, sin páginas fallidas. Las fechas explícitas de publicación van de `2018-01-09` a `2026-11-12`; 672 anuncios tienen fecha de fin de exposición. Los 697 tienen enlace a documento. El tablero da fecha de publicación/exposición y, con frecuencia, fin de exposición; el detalle aporta título, código del anuncio y adjuntos. No se encontraron campos de categoría original, procedimiento ni descripción separados en el tablón. No se añaden fechas cuando la fuente no las muestra.

La captura incluye todos los temas: actas, empleo, ordenanzas, ayudas, bandos y otros anuncios que aparecen en la fuente. Las categorías nuevas se conservan como `pendiente` para clasificación posterior.

## Planeamiento

Se conserva el output normal de proyectos: el [Plan de Ordenación Municipal (POM), publicado en el BOP y alojado en la web municipal](https://montealegredelcastillo.es/wp-content/uploads/2024/03/BOP-130-15-P-2-POM-MONTELAGRE.pdf). El registro identifica el plan, pero no se dispone de geometría verificada ni de un feed municipal de expedientes de planeamiento; `publication_ready` queda a falso. El BOP general de Albacete y el perfil de contratante son enlaces útiles pero no se incorporan al tablón: son servicios generales separados, no un espejo municipal del tablón.

## Límites

La cobertura depende de las listas públicas que Sedipualba expone al momento de cada lectura. No se detectaron fuentes oficiales adicionales de tablón o archivo municipal durante la revisión. Licencias y agenda siguen desactivadas; no se encontró un registro fiable público de licencias concedidas ni una agenda municipal que corresponda a esta captura.
