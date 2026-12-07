# Utrillas: research and capture coverage

## Official sources

- Municipal electronic sede: <https://utrillas.sedelectronica.es/info.0>
- Official municipal notice board (Gestiona): <https://utrillas.sedelectronica.es/board/>
- Sede transparency listing for urban planning: <https://utrillas.sedelectronica.es/transparency/f9cfb76d-8463-4377-8c52-447c027ffcaa/>
- Aragón SIUa archive linked by the municipal PGOU listing: <https://idearagon.aragon.es/archivoSIUa/index.jsp?CMUNIINE=44238&CARPETA=44238_Utrillas>
- Official municipal website: <https://ayuntamientoutrillas.es/>
- Municipal procurement profile is linked from the sede to the national procurement platform: <https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=jiJU32QRmHc%3D>

The sede's “Tablón de anuncios” menu points to `/board/`; the page lists municipal documents without subject filtering. The Gestiona table exposes title, expediente, procedure, category, description, publication date, and a document preview link. The preview page exposes document format, CSV, creation date, and a download action. The capture uses the shared Gestiona reader as required; its record URL is the official per-document preview URL. The Sede also exposes a separate transparency page linking “PGOU UTRILLAS” to the Aragón SIUa municipal archive. That verified current planning instrument remains enabled in the normal projects output, with no publication date or geometry inferred.

No additional municipal notice board or public historical archive was linked from the board or the sede menu during review. The board search form exists, but no archive selector or date/category filter was exposed. Thus this capture is the full publicly exposed current board snapshot, not an asserted historical gazette archive. The general BOP de Teruel and the independent procurement service are not treated as notice-board feeds. The municipal board's BOP notices remain included when posted there.

## Live capture

Capture performed through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. The source returned successfully and the shared reader followed the board's session-bound “Mostrar más” request to the terminal page state.

- Board list page visited: <https://utrillas.sedelectronica.es/board/>
- Pagination request: Gestiona Wicket AJAX request resolved from the board page's `more_results` link (one request; session token is transient).
- Result: 10 distinct notices, 1 pagination click, `truncated: false`, `complete: true`.
- Document preview links: 10, one for each captured notice; the CSV/download action is available on each preview page.
- Published categories exposed: all 10 rows say `Anuncios`.
- Procedures preserved: `Juzgado de Paz`, `Procedimiento Genérico`, `Sancionador Medioambiental y de Actividades`, `Selecciones de Personal y Provisiones de Puestos`, and `Disposiciones Normativas` (including repeated values).
- Explicit board publication dates available on all 10 rows, from `2025-07-31` through `2026-12-03`.
- The captured subjects include a judge-of-peace announcement, jury candidates, notices, an environmental sanction procedure, personnel selection, a sports-facility regulation, and the municipal financial plan. No topic filters were applied.
- Output evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

No request failures, page loops, or caps were observed. The complete flag describes the end of the currently exposed Gestiona board; no historical archive was offered there. The linked SIUa archive is a client-rendered application shell at the public URL; its record is linked from the sede transparency page, but the verified page does not itself document an issue date or geometry, so these fields are left empty.

## Other coverage decisions

- `proyectos.enabled: true`: retain the verified PGOU instrument linked from the municipal transparency listing to SIUa. The project record has no invented dates, coordinates, or geometry.
- `licencias.enabled: false`: no public register of granted individual licenses was verified; public application forms are not a register.
- `schedule.enabled: false`: no reliable municipal publication schedule was verified.
- `geocode.jitter_missing: false`.

## Deterministic validation

Ran with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_utrillas`; 3 tests passed. Tests cover a non-urbanism employment notice, a second-page notice, date/URL preservation, and the SIUa planning record's empty publication date.
