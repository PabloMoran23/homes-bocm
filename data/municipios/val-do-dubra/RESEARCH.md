# Val do Dubra — INE 15088

Investigated and captured on 2026-12-07 using public, read-only HTTP access. The notice capture is a union of the municipal e-sede board's recent pages and its date-range archive search. It does not filter by subject or category.

## Official sources

- [Official municipal notice board (Galician)](https://sede.valdodubra.gal/sxc/gl/informacion/tablon/index.html) — the Concello's e-sede, hosted by the Deputación da Coruña. The board explicitly says it shows the 100 most recent entries and offers a search form for older records. Its ten numeric pages were all visited.
- [Official Spanish board](https://sede.valdodubra.gal/sxc/es/informacion/tablon/index.html) — language mirror of the same board, not a separate source to union.
- [Municipal board entry example](https://sede.valdodubra.gal/sxc/gl/informacion/tablon/2026/ANUNCIO_PROG_20261127140004908.html) — public detail with category, publication date, expediente, description and attached files.
- [SIOTUGA current planning register](https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES) and its [Val do Dubra inventory link](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=15088) — official Xunta planning register. It identifies the current general planning instrument as Normas subsidiarias de planeamento, approved 1997-04-15, not adapted to LOUG.
- The e-sede also links to the [state public procurement profile](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&idBp=Z8ZV%2BPkCoaSmq21uxhbaVQ%3D%3D). This is a separate procurement service, so it is not part of this municipal board capture.
- The general [Boletín Oficial da Provincia da Coruña](https://bop.dacoruna.gal/) is a separate provincial gazette, not a dedicated Val do Dubra board or issue archive. It is not merged into this capture.

## Notice coverage and extraction

Live capture through `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/` returned `status: ok`, 147 rows, 9 pagination requests, `truncated: false`, and `complete: true`.

- Visited the base index (page 1) and exposed pages `?page=2` through `?page=10` (the page-1 link resolves to the same base listing); the board exposes at most 100 records in that view.
- Submitted the board's public archive form with an empty query and date range 01/01/1900–07/12/2026. The site reported 147 results and rendered all 147 in the response. The archive and recent pages were deduplicated by stable IDs.
- Fetched all 147 notice detail pages. All responded successfully during capture; no page was skipped. Captured records span publication dates 2014-05-08 through 2026-12-03. Each has an explicitly listed publication date.
- 139 records expose an expediente; 142 records expose one or more files (320 attachment/publication-receipt links total). A separate procedure field is not published by these pages. Original board categories are retained when the page presents them (142 records); five older news-style entries have no separate category label. Descriptions retain the notice text from the detail pages without site-wide footer text.
- All notices, including employment (53), ordinances/rules (15), planning (at least one category entry), budgets, public notices, agreements and other categories, remain pending classification in the shared pipeline. These category counts describe the returned capture and do not filter it.
- The e-sede's archive count matched the returned records, so the 100-item recent-view cap did not truncate the archive search. No server error, failed detail page, repeated page loop or capture cap was observed.

The local capture is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The separate project snapshot is `evidence/proyectos.jsonl`; it contains the one current general-plan record from SIOTUGA. It is not a feed of individual building projects, live planning applications or every modification. The record has no verified downloadable geometry, so coordinates remain null and `publication_ready` is false. No reliable granted-licence register was found; licences remain disabled. Scheduling is disabled and missing-coordinate jitter is false.

The archive search is date-based and unrestricted by keywords. The BOP and procurement profile above are mentioned as useful separate official services, not as omissions in the municipal board's completeness claim.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_val_do_dubra` — 4 tests passed. Tests cover a non-urbanism employment notice, multiple-page discovery and deduplication, notice-detail metadata, and the SIOTUGA planning record.
- Live `municipio.anuncios_runner.update` — 147 notices, complete state, zero truncation.
- Live SIOTUGA adapter extraction — 1 current planning record, no fabricated coordinates.
