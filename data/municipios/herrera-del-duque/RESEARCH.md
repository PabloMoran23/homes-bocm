# Herrera del Duque: fuentes y captura municipal

## Tablón oficial incluido

- La web oficial del [Ayuntamiento de Herrera del Duque](https://www.herreradelduque.com/) enlaza su [sede electrónica](https://herreradelduque.sedelectronica.es/) y el [tablón electrónico](https://herreradelduque.sedelectronica.es/board/). Esta es la única lista general de anuncios municipales que se ha verificado. El adaptador usa el lector compartido `municipio.gestiona_board.read_board`, que conserva todas las categorías y recorre las respuestas Wicket de «Mostrar más» en una sesión pública.
- No se ofrece un archivo histórico separado en el tablón. La lista vigente contiene elementos con fechas antiguas, pero no se presume que conserve publicaciones retiradas. El alcance temporal de la captura es por ello la lista pública que el tablón presenta al consultarlo.
- Se excluyó `https://aytoherrera.sedelectronica.es/board/`. Aunque el nombre del host parece coincidir, sus avisos sobre parcelas identifican Herrera (Sevilla), municipio distinto. No se asigna ninguna de esas filas al código INE `06063`.

## Captura y campos

La captura en vivo solicitada se ejecutó el 5 de diciembre de 2026 con `municipio.anuncios_runner.update` y `manifest._output_dir` fijado a `evidence/`. El lector obtuvo **21 anuncios**, hizo **2 cargas Wicket** tras la página inicial y terminó con `truncated=false` / `complete=true`. Se visitaron tres páginas del mismo tablón: la inicial y dos respuestas de «Mostrar más». No se detectaron fallos, repetición de página ni límite de lectura. El JSONL y el estado reproducibles están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Todas las 21 filas tienen título, URL oficial de vista del documento, expediente, procedimiento, categoría, descripción y fecha explícita de publicación. Las fechas publicadas abarcan `2021-12-15`–`2026-12-04` (13 fechas distintas). Ninguna fila expone fecha de fin. El enlace de la fila abre la vista oficial del documento; el propio visor presenta el PDF mediante un `iframe`. No se añadieron fechas ni adjuntos inferidos.

La cobertura no filtra por tema. La captura incluye, entre otras, contratación, disposiciones normativas y presupuestarias, autorizaciones ambientales, un bando sobre matanzas domiciliarias, el plan municipal ante incendios forestales y la gestión de colonias felinas. Estos registros diversos confirman que el lector no selecciona por palabras clave o categorías.

## Comprobación independiente de registros reales

Además de la prueba de paginación con HTML determinista, se abrió el visor público de documentos de filas reales capturadas y se revisó el PDF servido en su `iframe`, usando una sesión pública con cookie:

- Expediente `1577/2026`, «ANUNCIO APROBACIÓN INICIAL BOP 230 DE 2 DE DICIEMBRE»: PDF del BOP de Badajoz que identifica al Ayuntamiento de Herrera del Duque y la aprobación inicial del reglamento municipal de escuelas deportivas.
- Expediente `1300/2026`, «4.Bando Campaña Matanzas Domiciliarias 2026-2027»: el PDF contiene el bando y menciona el Servicio Veterinario Oficial de Herrera del Duque.
- Expediente `923/2026`, «PAMIF»: el PDF es el Plan de Actuación Municipal ante Riesgo de Incendio Forestal de Herrera del Duque.
- Expediente `936/2025`, «RDO_ACUERDO_Y_PROGRAMA_GESTION_COLONIAS_FELINAS_HERRERA»: el PDF identifica al Ayuntamiento de Herrera del Duque.

Las vistas devolvieron HTTP 200 y los PDF correspondieron a la materia/título de cada fila. El test `python -m unittest municipio.test_herrera_del_duque` valida además la lectura de más de una página, la conservación de un aviso no urbanístico y que el adaptador consulta solo la URL configurada.

## Fuentes relacionadas y límites de alcance

- La Diputación de Badajoz mantiene un [Tablón de Empleo](https://www.dip-badajoz.es/templeo/), con convocatorias etiquetadas para Herrera del Duque. Es un servicio provincial temático, no el tablón municipal general ni un archivo dedicado que replique todas sus publicaciones. Se deja fuera de esta captura amplia y se señala como recurso complementario.
- El [BOP de Badajoz](https://www.dip-badajoz.es/bop) es un boletín provincial general; no se mezcla con el tablón municipal. El [servicio de licitación electrónica de municipios de la Diputación](https://licitacionmunicipios.dip-badajoz.es/) es independiente y también queda fuera, salvo los anuncios que el Ayuntamiento publique en su tablón municipal.
- No se verificó un feed público fiable de planeamiento que proporcione un inventario municipal. Los anuncios de planeamiento que aparezcan en el tablón quedan incluidos junto al resto, pero esto no constituye un inventario de proyectos; `proyectos.enabled` permanece en `false`. Licencias y calendario se mantienen desactivados, y `geocode.jitter_missing` en `false`.
