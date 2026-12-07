# Oia: fuentes y cobertura

## Tablón municipal

- Fuente oficial consultada: [Taboleiro de anuncios da Sede Electrónica de Oia](https://oia.sedelectronica.es/board/).
- La sede municipal también enlaza a esta oficina desde su [portal institucional](https://www.concellodeoia.es/) (entrada «Transparencia»); el tablón usa Gestiona (`oia.sedelectronica.es`). El manifest habilita `anuncios.enabled: true` y fija la URL del tablón para que lo lea `municipio.gestiona_board`.
- El lector recorrió la página inicial y una respuesta Wicket de «Mostrar máis» (2 respuestas HTTP, 1 clic, 12 anuncios únicos). La lectura final comunicó `truncated: false`; la evidencia HTTP está en `evidence/oia-board-page-1.html` y `evidence/oia-board-page-2.html`; el resultado de captura y estado está en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/oia-capture-summary.json`.
- En esta captura, la categoría original fue `Anuncios` (9), `Axudas e Subvencións` (2) y `Urbanismo` (1). Se conservaron los procedimientos mostrados: Procedemento Xenérico (5), Seguridade Pública (2), Concesión de Subvencións (2), Xestión de Unidades Funerarias (1), Actuacións Urbanísticas (1) y Ordenanza Reguladora de Creación e Funcionamento do Rexistro Electrónico Municipal (1). Los 12 registros tienen título, expediente, procedimiento, categoría, descripción, URL de previsualización y fecha explícita de publicación; las fechas encontradas son 2015-08-11, 2025-01-15, 2026-01-12, 2026-04-08, 2026-10-08, 2026-10-09, 2026-11-23, 2026-11-25, 2026-11-26 y 2026-11-30. No se asignaron fechas de fin ausentes.
- La sede ofrece la paginación «Mostrar máis» del listado. No se encontró un enlace a un archivo histórico público separado en la oficina ni en el sitio municipal durante la revisión; el listado visible sí conserva publicaciones antiguas (incluida una de 2015). No se afirma que exista un archivo fuera de esas fuentes públicas.
- El BOPPO general y la Plataforma de Contratación del Sector Público no se agregan como feeds: no son espejos municipales dedicados. La sede enlaza documentos de anuncios que también pueden mencionar el BOPPO. Enlaces útiles: [Normativa municipal](https://www.concellodeoia.es/normativa/) y [página municipal sobre a modificación das Normas Subsidiarias](https://www.concellodeoia.es/oia-adapta-as-normas-subsidiarias-novos-criterios-de-altura-dos-locais-e-cambios-de-uso-permitidos/).

## Planeamiento, licencias y otros pasos

- No se encontró un feed municipal fiable de expedientes de planeamiento: la [etiqueta municipal PXOM](https://www.concellodeoia.es/tag/pxom/) ofrece noticias históricas y documentación contextual, y la página de normativa ofrece normas, pero ninguna proporciona un inventario actual estructurado de proyectos/expedientes para mantener como captura normal. Por ello `proyectos.enabled: false`. Las Normas Subsidiarias y sus modificaciones son documentación normativa publicada; no se convierten en registros de feed.
- No se verificó un registro público de licencias concedidas; `licencias.enabled: false`.
- `schedule.enabled: false`; no se configuró un calendario público fiable. `geocode.jitter_missing: false`.

## Captura y validación

- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`: `status=ok`, 12 filas, 1 clic y lectura completa. No se filtraron anuncios por tema, categoría ni fecha. El pipeline marca las capturas nuevas como `pendiente`.
- Parser probado con un anuncio de empleo (no urbanismo) y una respuesta paginada con otro anuncio de contratación; pruebas ejecutadas con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_oia` (3 pruebas, todas correctas).
