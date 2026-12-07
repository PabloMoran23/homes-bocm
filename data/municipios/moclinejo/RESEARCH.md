# Investigación municipal: Moclinejo

## Tablón municipal

- Tablón oficial usado: [Tablón de anuncios de la sede electrónica del Ayuntamiento](https://sede.malaga.es/moclinejo/tablon-de-anuncios/), alojado por la Diputación Provincial de Málaga. Es una página dedicada exclusivamente a Moclinejo, por lo que entra en el ámbito de captura.
- Sede Gestiona oficial antigua: [moclinejo.sedelectronica.es/board/](https://moclinejo.sedelectronica.es/board/). El 2026-12-06 respondió HTTP 200 con el aviso “La página solicitada se encuentra deshabilitada en estos momentos” y la sede informó estar temporalmente inactiva. La portada redirigió a una página “Sede Electrónica Inactiva”.
- El espejo municipal de Diputación respondió correctamente el 2026-12-06. La lista muestra 2 avisos, ambos de la unidad Padrón:
  - 2026-11-24 — “DATOS CENSO ELECTORAL”, descripción “DATOS CENSO ELECTORAL OCTUBRE 2026”.
  - 2024-12-20 — “Lista definitiva candidatos jurado”, descripción “Lista definitiva candidatos jurado 2024-2026”.
- En la respuesta pública hay una sola tabla de anuncios con dos filas y no se ofrecen enlaces de paginación, archivo, filtros o controles de “mostrar más”. Se capturan todos los registros que expone esta lista sin filtrar por categoría o fecha. No se afirma que la página publique el histórico de avisos ya retirados.
- La página municipal de [Boletines oficiales](https://sede.malaga.es/moclinejo/boletines-oficiales/) ofrece el BOP de Málaga, boletines provinciales, autonómicos, BOE y Unión Europea y enlaza el Tablón Edictal Único del BOE para notificaciones. No es un archivo propio de edictos municipales; los boletines generales y el TEU general quedan fuera del lector del tablón. El BOP es útil como fuente de edictos municipales legalmente publicados, pero no se presenta como un feed dedicado y exhaustivo del Ayuntamiento.

## Planeamiento

- La [publicación oficial del BOJA](https://www.juntadeandalucia.es/boja/2009/76/54) documenta la resolución relativa al Proyecto de Delimitación de Suelo Urbano de Moclinejo. Es una fuente verificable para la ficha del planeamiento, no una geometría ni un inventario de actuaciones de obra. La salida de proyectos conserva el instrumento sin coordenadas y con `publication_ready: false`.
- No se identificó un feed municipal fiable de licencias concedidas; `licencias.enabled` queda en `false`.

## Cobertura y evidencia de ejecución

- Lista consultada: 1 URL, la página municipal de tablón; páginas recorridas en la captura: 1; anuncios capturados: 2; consultas de página adicionales: 0; `truncated`: `false`.
- Metadatos de avisos disponibles: título, fecha publicada, unidad tramitadora y descripción. No se muestra categoría ni expediente. Los botones “Ver” cargan documentos mediante una operación JavaScript; no exponen un enlace de descarga estable en el HTML inicial, así que no se fabrica una URL de adjunto.
- Fechas capturadas según el portal: `2026-11-24` y `2024-12-20`. La captura incluye clasificación pendiente de la tubería compartida.
- Respuestas HTML preservadas en `evidence/source_0.html`, `evidence/source_1.html` y `evidence/moclinejo_tablon-de-anuncios.html`; el JS público de la sede se conserva en `evidence/sede.js`.
- El resultado live local quedó en `evidence/anuncios.jsonl` con estado en `evidence/anuncios_state.json`.
