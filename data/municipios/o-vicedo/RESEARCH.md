# O Vicedo: fuentes de anuncios y cobertura

## Fuentes verificadas

- Tablón municipal vigente de la sede Gestiona: [https://concellodovicedo.sedelectronica.es/board/](https://concellodovicedo.sedelectronica.es/board/). Lectura pública con el lector compartido `municipio.gestiona_board.read_board`; la sede también identifica su página de inicio en [https://concellodovicedo.sedelectronica.es/info.0](https://concellodovicedo.sedelectronica.es/info.0).
- Archivo municipal de [Avisos](https://concellodovicedo.org/categoria/actualidade/avisos/) (el acceso corto [https://concellodovicedo.org/avisos/](https://concellodovicedo.org/avisos/) conduce a este archivo). La página HTML expone navegación paginada, pero las URLs de páginas siguientes repiten las publicaciones iniciales. Se leyó el archivo público completo mediante la API oficial de solo lectura: [API de Avisos](https://concellodovicedo.org/wp-json/wp/v2/posts?categories=16&per_page=100&page=1).
- Archivo municipal [Taboleiro de anuncios](https://concellodovicedo.org/categoria/taboleiro-de-anuncios/), incluido su archivo histórico. Se consultó la API pública oficial para la categoría 254: [API do Taboleiro](https://concellodovicedo.org/wp-json/wp/v2/posts?categories=254&per_page=100&page=1).
- El portal municipal ofrece además el [taboleiro del área de emprego](https://concellodovicedo.org/emprego-e-promocion-economica/taboleiro-de-anuncios/), que muestra publicaciones del archivo de anuncios y filtros temáticos. No se usaron esos filtros: se capturaron las dos categorías completas sin selección por asunto.

Las dos categorías de WordPress se solapan: la API comunicó 388 entradas para Avisos y 387 para Taboleiro; sus 387 IDs compartidos se consolidaron, dejando 388 publicaciones únicas. Se unieron con los 13 anuncios vigentes del tablón Gestiona. No hubo duplicados por título y fecha entre el tablón vigente y el archivo WordPress. El resultado fue de **401 registros** con IDs únicos. El BOP general de Lugo y el perfil de contratación externo enlazado desde la web municipal son servicios provinciales/sectoriales separados; no se incorporan como si fueran el tablón municipal.

## Captura en vivo

Ejecución de `municipio.anuncios_runner.update` el **2026-12-06** (captura registrada a `2026-12-06T10:57:41+00:00`): estado `ok`, **401** filas, `truncated: false`, `complete: true`. Se visitó una página del tablón Gestiona (13 filas, sin botón de página siguiente) y cuatro páginas API por cada archivo de WordPress (ocho peticiones API en total). El total de WordPress fue 388 filas en Avisos y 387 en Taboleiro antes de deduplicar. No hubo páginas fallidas, límites alcanzados ni bucles.

- Gestiona: 13/13 filas con título, URL de documento, fecha de publicación, categoría y procedimiento; los expedientes se conservan cuando aparecen. Fechas expresas entre **2020-07-01** y **2026-12-04**.
- Archivos WordPress: 388/388 publicaciones con título, URL del artículo y fecha de publicación entre **2022-02-15** y **2026-12-04**; 387 contienen descripción y 11 incluyen enlaces a archivos adjuntos detectables. Se conservan las categorías originales devueltas por la API; no se deducen expediente ni procedimiento cuando el artículo no los publica como tales.
- Los anuncios nuevos quedan con `clase: pendiente`, conforme al flujo compartido.

Las respuestas originales consultadas se conservaron en `evidence/`: `gestiona-page-001.html`, las ocho respuestas `wordpress-*-page-*.json`, `capture_sources.json`, `anuncios.jsonl` y `anuncios_state.json`.

## Planeamiento y otros módulos

La página municipal de [Urbanismo](https://concellodovicedo.org/urbanismo/) enlaza documentación denominada PXOM en la sede electrónica, pero no se verificó un inventario público de proyectos/actuaciones que permita una captura fiable y completa. Por ello `proyectos.enabled: false`. El perfil de contratación enlazado desde esa página es un servicio separado, no el archivo de anuncios municipales. `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.
