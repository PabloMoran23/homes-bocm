# Carnota: investigación de fuentes

## Cobertura de anuncios

La fuente principal es el [Tablón de anuncios de la sede electrónica de Carnota](https://sede.carnota.gal/sxc/es/informacion/tablon/), servido por la plataforma de administración electrónica de la Diputación de A Coruña. La página indica que muestra los 100 anuncios más recientes y ofrece páginas numeradas y un buscador por intervalo de fechas. Se recorrieron la portada y las 10 páginas numeradas, y se consultó el archivo desde `1900-01-01` hasta `2026-12-07`. Cuando una búsqueda superaba los 50 resultados mostrados por el sitio, se dividió el intervalo hasta recuperar las respuestas completas.

También se incluyó el archivo oficial [Taboleiro de Anuncios del Ayuntamiento](https://www.carnota.gal/taboleiro-anuncios/), que publica enlaces a noticias municipales dedicadas a anuncios. Cada una de sus 148 publicaciones enlazadas se consultó para recuperar la fecha, el texto y los adjuntos disponibles. La variante inglesa de la página es un selector de idioma y no un archivo distinto.

La captura del 2026-12-07 devolvió 271 registros deduplicados: 123 de la sede y 148 del archivo municipal. Se visitaron 301 páginas y respuestas: 11 páginas de listado de la sede, 17 búsquedas del archivo por intervalos, 124 páginas de detalle de la sede, la página del archivo municipal y 148 páginas de detalle municipales. No hubo errores de página ni rangos de búsqueda sin resolver; el estado del lector fue `complete: true`.

La sede acreditó fecha de publicación en los 123 registros (desde `2013-02-13` hasta `2026-11-23`), categoría original en sus fichas, descripción en 121, expediente en 50 y adjuntos en 117. El archivo municipal acreditó fecha en 116 de sus 148 entradas (desde `2018-08-22` hasta `2026-03-26`); se conservaron las descripciones en las 148 y los adjuntos en 90. Los campos que la fuente no publica quedan vacíos. Todas las capturas quedan como `pendiente` para clasificación posterior.

La evidencia del listado, las diez páginas numeradas, la respuesta de búsqueda amplia, una ficha oficial de anuncio y la página municipal se conserva en `evidence/source_pages/`. El resultado normalizado y su estado de captura están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Fuentes relacionadas

- El [BOP de A Coruña](https://bop.dacoruna.gal/) aparece como enlace de interés de la sede, pero es el boletín provincial general, no un espejo dedicado exclusivamente a Carnota; no se mezcla con la captura municipal.
- El [Perfil del Contratante](https://www.carnota.gal/index.php?option=com_content&view=article&id=361&Itemid=184) es otro servicio independiente. Se deja como enlace útil y no se trata como tablón municipal.
- La sede publica todas las categorías juntas. No se aplicaron filtros por materia, fecha o categoría; por tanto se incluyen anuncios de empleo, ordenanzas, sesiones, padrones, avisos y otras materias que aparezcan en las listas oficiales.

## Planeamiento y otros flujos

No se verificó un feed municipal fiable y completo de proyectos de planeamiento que permita capturar expedientes activos de forma mantenible. La documentación sobre las Normas Subsidiarias vigentes y los anuncios urbanísticos individuales no constituyen por sí mismos un inventario de proyectos. Por ello `proyectos.enabled` permanece en `false`. Tampoco se verificó un registro público y completo de licencias concedidas (`licencias.enabled: false`). La agenda programada queda deshabilitada (`schedule.enabled: false`) y `geocode.jitter_missing` permanece en `false`.
