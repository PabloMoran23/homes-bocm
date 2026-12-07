# Villamayor de Santiago: capture research

## Announcement sources

- Primary official municipal board: [https://villamayordesantiago.sedelectronica.es/board/](https://villamayordesantiago.sedelectronica.es/board/). The municipal seat's home page links to this board. It is an esPublico Gestiona board, so the manifest enables the shared `municipio.gestiona_board` reader.
- The board's public table exposes document title, expediente, procedure, category, description, publication date, and a `preview-document` URL. The board contains a **Mostrar más** control; the shared reader followed its Wicket pagination to exhaustion.
- Municipal website's [Tablón de anuncios page](https://www.villamayordesantiago.es/tablon-de-anucios/) is a contact/instructions page, not another list of notices. Its body asks readers to submit notices by email or telephone; it links to the electronic seat. It returned HTTP 200 on 2026-12-06.
- The municipal [Urbanismo news category](https://www.villamayordesantiago.es/noticias-y-actualidad/urbanismo-y-medio-ambiente/) is a paginated news archive with articles about works and links to the state procurement platform. It is not a formal notice board or a complete municipal planning inventory. No records from it were substituted for board announcements.

## Live capture

Capture run: 2026-12-06, using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python` and `municipio.anuncios_runner.update`, with `manifest._output_dir` set to the supplied `evidence/` directory.

- Board URL: https://villamayordesantiago.sedelectronica.es/board/
- Pages visited: 5 total (initial board page plus 4 **Mostrar más** AJAX pages).
- Notices returned: 45, all retained without subject, category, or date filters; IDs are stable Gestiona IDs based on the board host and document UUID.
- State: `complete: true`, `clicks: 4`, `rows: 45` in `evidence/anuncios_state.json`.
- Publication dates explicitly shown: 2025-06-07 through 2026-11-26; all 45 rows had publication dates. No end dates were shown.
- All 45 rows exposed an expediente field, procedure, original category (`Anuncios`), description, source preview URL, and document UUID. The rows include employment, ordinances, budget, tax, and other notices. No attachment field was listed in the board table.
- All records remain `clase: pendiente` for later classification.
- The board page has no exposed archive link, archived/current selector, or separate historical notices page. The capture is complete for the public board listing, but does not claim historical notices no longer exposed by the board.

Evidence saved under `evidence/`: `board-page-1.html`, `municipal-website-notice-page.html`, `municipal-urbanismo-list.html`, `anuncios.jsonl`, and `anuncios_state.json`.

## Other official links and coverage

- [Diputación de Cuenca electronic seat](https://sede.dipucuenca.es/) links to the provincial BOP and its general notice board. These are provincial feeds, not a dedicated Villamayor de Santiago board, so they are not included in this municipal capture.
- [State procurement platform](https://contrataciondelestado.es/) is linked from the municipal urbanism news archive. It is a separate procurement service and is not included as a notice feed.
- The [Castilla-La Mancha urbanism portal](https://urbanismo.castillalamancha.es/) publishes planning material and official regional planning information, but research did not verify a live municipal project/expedient feed from the municipality. The available information describes adopted planning and regional proceedings rather than a complete current municipal project inventory. `proyectos.enabled` is therefore false. Licences and schedule are disabled; no coordinates were inferred and `geocode.jitter_missing` is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villamayor_de_santiago` passed (3 tests), including a non-urbanism notice and a two-page pagination fixture.
