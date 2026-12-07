# Arbo — INE 36001

## Official notice sources

- [Current electronic seat notice board](https://concellodearbo.sedelectronica.gal/board/) — direct public board route, read successfully on 2026-12-06. The shared Gestiona reader followed the “Mostrar máis” AJAX pagination to its end.
- [Municipal website notice board and archive](https://concellodearbo.es/eportal/portal/index.php?id_seccion=80) — official municipal board with 16 advertised pages, five entries per page. The adapter fetched offsets 0, 5, …, 75. Each card provides a notice title and may link its original attachment. Cards do not expose publication-date, category, procedure, or expediente fields.
- [Municipal homepage](https://concellodearbo.es/eportal/portal/) also links the board and shows a subset of its entries. It is not a separate feed; the dedicated board archive above is the comprehensive list.

The general [BOPPO](https://boppo.depo.gal/) and independent procurement service are not included: they are separate provincial/service feeds, not Arbo’s dedicated board or a dedicated municipal issue archive. No other dedicated Arbo gazette was found during source discovery. The old municipal website’s “P.X.O.M” link is static planning information, not a reliable public feed of planning cases; therefore `proyectos.enabled` is false. No public granted-licence register was verified. Scheduling remains disabled, and missing coordinates are never jittered.

## Capture and coverage

Live capture used `municipio.anuncios_runner.update` with the Arbo manifest and `manifest._output_dir` set to the local `evidence/` directory. It completed on 2026-12-06 with status `ok`, `complete: true`, and no gaps reported by either reader:

- Current Gestiona board: 12 notices, initial page plus one “Mostrar máis” request; no additional page remained.
- Municipal historical board archive: all 16 pages, offsets 0 through 75, 80 notices.
- Deduplicated union: 92 notices. IDs include a stable source namespace and the source document identifier. All records remain `clase: pendiente` for later classification.
- The current board supplied explicit publication dates for all 12 current notices (range 2025-01-20 through 2026-12-03), plus category, procedure, expediente, and descriptions for all 12. It supplied no end dates.
- The archive listing supplied 64 attachment links across its 80 notices. No publication dates are exposed in those archive cards; they are left null. The cards sometimes have a description, but do not expose original category, procedure, or expediente fields.
- The runner reports 17 clicks/page operations (one current-board AJAX click plus 16 archive pages); the first current-board page is an additional request. The archive announced 16 total pages and the final page was reached.

The seat landing route `/info.0` redirected repeatedly when checked directly, but its explicit public `/board/` route worked and returned the complete board. This did not prevent capture. The archived notices are a historic list, while the seat board shows its currently exposed list; the adapter unions both without category or date filters.

## Implementation and validation

`municipio/adapters/arbo.py` reads both sources, preserves source URLs, attachment URLs and original Gestiona fields, and flags truncation if a source page fails or the archive page cap is reached. `municipio/test_arbo.py` verifies a non-urbanism employment notice and traversal of multiple archive pages.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arbo` passed (2 tests). The evidence capture is in the workspace `evidence/` directory (`anuncios.jsonl` and `anuncios_state.json`).
