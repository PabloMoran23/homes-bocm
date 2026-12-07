# Camporrobles: official feeds and coverage

## Municipal notices

- Official electronic seat and board: <https://camporrobles.sedelectronica.es/board/>
- Seat home, which links to the same board: <https://camporrobles.sedelectronica.es/info.0>
- The board is Gestiona. `anuncios.enabled: true` and `anuncios.board_url` are set in the manifest; `CamporroblesAyuntamientoAdapter` uses `municipio.gestiona_board.read_board`.
- The public board exposes one active list with a “Más publicaciones” Wicket control. A live read on 2026-12-06 loaded the first page and one continuation page: 13 notices total, 10 on the first page and 3 additional, `clicks: 1`, `truncated: false`, `complete: true`. No separate public historical-board/archive control was exposed on the board page.
- The capture contains all notices regardless of topic. Original source categories: `Anuncios` (8), `Presupuesto` (2), `Bandos` (1), and `Órganos de gobierno` (2). Dates, expediente, procedure, category, description, preview URL, and document ID were present on all 13 rows; the board exposed no end date. Publication dates range from `2024-02-13` to `2026-12-03`.
- The capture includes non-urbanism material such as election records, tender amendments, budget notices, subsidies, and plenary agreements. Each item retains its original category/procedure and is pending classification in the shared pipeline.
- Public source evidence from the live run is saved under `evidence/`: `anuncios.jsonl`, `anuncios_state.json`, `board-first.html`, and the two pages read under `source-pages/board/`.

## Dedicated planning feed

- Generalitat Valenciana, official Registro Autonómico de Instrumentos de Planeamiento Urbanístico (REPLA), Valencia province index: <https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/>
- Camporrobles municipal directory identified by its official INE code: <https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46080%20CAMPORROBLES/>
- The adapter recursively reads the municipal directory tree, capturing named plan folders and all linked documents. Live capture on 2026-12-06 visited 40 index pages and produced 9 plan records: 7 under `1 P. GENERAL` and 2 under `2 P. DIFERIDO`, with 150 linked documents total. The register listings do not provide publication dates, so dates are left empty; dates are not inferred from folder names. The source provides documents but no verified geometry.
- Raw official index pages and an index of their URLs are preserved under `evidence/source-pages/planning/`; the parsed output is `evidence/proyectos.jsonl`.

## Other official pages reviewed

- The official seat's transparency portal is <https://camporrobles.sedelectronica.es/transparency>. It is a disclosure/document catalogue with topic sections (including urbanism), not a separately identified notice-board mirror; it is useful for transparency research but is not merged as another notices feed.
- The seat links a separate <https://camporrobles.sedelectronica.es/contractor-profile-list> contractor profile. It is an independent procurement service, outside the municipal notice-board capture. Tender notices that the municipality also publishes on the board are included there.
- A BOP document is linked from a captured municipal notice, but the general BOP is a separate provincial gazette, not a dedicated Camporrobles issue archive; it is not crawled as a second source.
- No reliable public register of granted licences was verified. Licences and schedule remain disabled. Planning remains enabled from the official REPLA feed. Missing coordinates are not jittered.

## Validation

- Deterministic parser tests: `python -m unittest municipio.test_camporrobles` (3 tests passed with the requested local virtualenv).
- Live notice capture through `municipio.anuncios_runner.update`: 13 rows, complete, not truncated.
- Live planning capture: 9 records from 40 visited index pages.
