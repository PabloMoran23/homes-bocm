# La Gineta — INE 02035

## Official sources

- https://lagineta.sedipualba.es/ — official municipal electronic seat (Sedipualb@), confirmed by its legal notice.
- https://lagineta.sedipualba.es/tablondeanuncios/default.aspx — official municipal board, accessible without login. The landing page exposes the latest ten notices; the published list identifies three pages with 30 rows per page.
- https://lagineta.sedipualba.es/tablondeanuncios/tablon_rss.aspx — official RSS feed, but it contains only the latest 30 notices and is not a full archive.
- https://lagineta.sedipualba.es/tablondeanuncios/anuncio.aspx?id=74044 — example public detail page, with published date and announcement ID.
- The seat also links a Perfil de Contratante at https://contrataciondelestado.es/. This is a separate procurement service and is not included in the municipal board capture. General BOP Albacete issues are likewise outside scope; individual municipal notices are captured from their official board copies.

## Capture and coverage

The adapter requests the board with public read-only HTTP access and parses every notice row on each retrieved page, then reads public detail pages for publication dates, IDs and attachment links where available. Dates are normalized from the explicit board display interval. No dates are inferred. IDs use the official announcement ID.

A live read on 2026-12-06 retrieved 30 notice rows from page 1, with explicit publication-start dates spanning 2024-06-10 through 2026-11-19 and explicit display-end dates through 2027-12-31 (one source row uses 2999 as the end date). The adapter also visited all 30 public detail pages. The rows expose announcement IDs, titles, URL and board display date interval; available detail pages can add announcement ID and attached file links. The board does not expose a separate original category, procedure or description field in the listing/detail markup inspected. The RSS feed independently confirmed the same latest-page records and included non-urbanism matters, including public employment, tax/subsidy publicity, electoral-roll information and a water-service notice. The board selector advertises pages 1–3, but its ASP.NET postback did not advance from page 1 using the public request; the selector returned page 1 again. Therefore pages 2 and 3 remain uncollected and the live capture is partial (`truncated: true`). No authentication was used. Recheck the public paging mechanism before claiming complete board coverage.

No reliable dedicated feed for current planning projects was verified, so `proyectos.enabled` is false. Licences and schedule are disabled; missing-coordinate jitter is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_gineta`: 3 tests passed (non-urbanism notice, multi-page row union/identity, explicit detail date).

Live `anuncios_runner.update` with `manifest._output_dir` set to the absolute `evidence/` directory: status `ok`, 30 rows, 0 page advances, `truncated: true`; all 30 records were written pending classification. `evidence/anuncios_state.json` records `complete: false`; `evidence/anuncios.jsonl` preserves the recovered notices. This does not satisfy complete-board coverage, and the municipal adapter batch is blocked pending a verified way to traverse pages 2–3.
