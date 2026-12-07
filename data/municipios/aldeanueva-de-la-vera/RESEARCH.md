# Aldeanueva de la Vera — INE 10014

Live research and capture run: 2026-12-06. Public, read-only requests only.

## Official announcement sources

- [Gestiona e-sede announcement board](https://aldeanuevadelavera.sedelectronica.es/board/) — HTTP 200. The shared Gestiona reader fetched the initial board page and followed one Wicket “Mostrar más” request. It returned 14 current notices and confirmed the end of the board (`truncated: false` for this source). The home/info page exposes the same board preview; it is not a separate list. No archive control was exposed on the board.
- [Municipal website: Tablón de Anuncios](https://www.aldeanuevadelavera.es/tablon-de-anuncios/) — HTTP 200. This is a separate, official municipal mirror/archive. The list exposed 100 unique article links, each opened and parsed (100 detail pages, all HTTP 200), for 100 additional notices. The articles include explicit Spanish publication dates and a linked BOP document. Dates range from 2021-02-08 through 2026-10-21. The items preserve BOP reference as `expediente`; no separate category or procedure is shown there.
- The mirror list exposes exactly 100 items and no next-page control. Requests with larger `delta` values did not expose further entries. Because this is a hard display limit without an end marker, the adapter marks the combined result `truncated: true`; older mirror entries may be hidden. No private/session-gated source was used.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/` using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.

- Result: `status: ok`, 114 records, 102 additional-page/detail requests, `truncated: true`, and 114 unique stable IDs.
- Pages visited: 2 Gestiona board pages (initial plus one AJAX continuation), the municipal mirror index, and its 100 article pages (103 HTTP pages total across sources).
- Gestiona contribution: 14 records, all with explicit publication dates from 2025-03-05 through 2026-12-02; all preserve source title, expediente, original category and procedure. Categories present include `Anuncios`, `Ayudas y Subvenciones`, and `Empleo Público`; rows link to official Gestiona preview documents.
- Municipal mirror contribution: 100 records, all with explicit publication dates from 2021-02-08 through 2026-10-21; each has its municipal article URL, BOP reference, and linked official BOP document URL. The mirror supplies no separate category/procedure values, so these remain empty.
- All 114 records remain `clase: pendiente` under the shared pipeline. Non-urbanism examples include election count records, employment-pool announcements, and subsidy notices.
- Capture evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The state correctly records `complete: false` because of the 100-item municipal mirror display limit.

## Other official pages reviewed

- [Municipal urbanism index](https://www.aldeanuevadelavera.es/urbanismo), [PGOU page](https://www.aldeanuevadelavera.es/plan-general-de-ordenacion-urbana-pgou-), [urbanism agreements page](https://www.aldeanuevadelavera.es/convenios-y-actuaciones-urbanisticas), and linked current-works/environment pages returned page shells without published planning records or documents. No reliable municipal planning/project feed was verified, so `proyectos.enabled` is false. This does not affect the separate announcement capture.
- The general [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) and [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) are useful separate services. Only BOP documents linked from the dedicated municipal mirror were captured; unrelated general BOP and procurement feeds are outside this municipal-board capture.
- `licencias.enabled: false`, `schedule.enabled: false`, and `geocode.jitter_missing: false`.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_aldeanueva_de_la_vera` — 3 tests passed. Tests cover a non-urbanism notice, Gestiona pagination, and parsing a dated municipal mirror item with its attached document link.
