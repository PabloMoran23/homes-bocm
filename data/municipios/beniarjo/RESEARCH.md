# Beniarjó: fuentes y captura

## Fuentes oficiales revisadas

- **Tablón municipal activo (incluye todas las categorías):** [https://beniarjo.sedelectronica.es/board/](https://beniarjo.sedelectronica.es/board/), titularidad de la Seu Electrònica municipal y servido por Gestiona. Es el tablón enlazado desde la sede (la portada `info.0` no respondió de forma estable en esta revisión); los documentos se enlazan mediante sus páginas oficiales `preview-document`.
- **Portada de la sede:** [https://beniarjo.sedelectronica.es/info.0](https://beniarjo.sedelectronica.es/info.0). La navegación automática recibió una redirección circular, por lo que se usó el propio enlace de navegación visible en el tablón y la evidencia indexada de la sede.
- **Sede de Beniarjó:** [https://www.beniarjo.es](https://www.beniarjo.es). No se pudo obtener esta página en la revisión directa (timeout). No se encontró un tablón municipal alternativo en dominio de diputación.
- **Enlaces útiles, no capturados:** el [BOP de València](https://bop.dival.es/) y el [DOGV](https://dogv.gva.es/) publican edictos generales o extractos legales, pero no son un tablón dedicado al municipio; quedan fuera del ámbito solicitado. No se halló un archivo histórico expuesto en el tablón de la sede.

## Cobertura comprobada

La captura de esta revisión consultó `https://beniarjo.sedelectronica.es/board/`: una página HTML del tablón, siete anuncios únicos, cero llamadas de paginación y estado no truncado. El listado estaba accesible sin autenticación. La página ofrecía siete filas activas y no mostró control de «Mostrar más», archivo, filtro por categoría ni paginación adicional. No se filtraron anuncios por tema.

La sede provee título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista del documento. Los siete anuncios devolvieron fecha explícita: 2026-11-25 (2), 2026-11-24, 2026-11-17, 2026-11-06, 2026-09-09 y 2026-01-09. No se expuso fecha de fin en las filas. Los registros abarcan ordenanzas, ayudas deportivas, convenio y oferta de empleo público, entre otros. El lector conserva los campos del catálogo original y genera IDs estables a partir de sede y documento.

La fuente se trata como un tablón de anuncios vigentes, no como archivo histórico: no se afirma cobertura de avisos ya retirados ni de un archivo no expuesto. La solicitud automatizada a la portada de la sede encontró una redirección circular y la web municipal tuvo timeout; ambos límites quedan anotados. La descarga directa del tablón sí tuvo éxito y se usó para la captura.

## Planeamiento y otros feeds

El tablón general incluye avisos de urbanismo cuando se publican allí, pero no se verificó un inventario fiable de proyectos o planeamiento con metadatos de publicación, así que `proyectos.enabled` permanece en `false`. `licencias.enabled` también permanece en `false`: no se encontró un registro público de licencias concedidas. `schedule.enabled` es `false` y `geocode.jitter_missing` es `false`.
