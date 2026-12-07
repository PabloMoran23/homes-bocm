# Simat de la Valldigna — INE 46231

## Official sources

- Current municipal electronic notice board: https://simatdelavalldigna.sede.dival.es/tablondeanuncios/ . Public Sedipualba board, no login. The checked page exposes current notices with official notice IDs and dates. The municipal home also links to the board at https://simatdelavalldigna.sede.dival.es/default.aspx.
- Dedicated official archive mirror: https://simat.portal-transparencia.com/tauler/?lang=es . The municipality describes this as the place where expired electronic-board notices are kept. It reported 19 current notices and 44 archived notices on 2026-12-05, and links notices to original Sedipualba documents. The page includes a client-side “show more” control; all 44 archived entries were present in its returned HTML during the live capture. The adapter parses all returned rows, unions both sources, and deduplicates by official document ID.
- Useful planning pages: https://simat.portal-transparencia.com/planejament/?lang=es (34 planning documents) and https://simat.portal-transparencia.com/planejament-tramitacio/ (planning in process). The official transparency portal exposes source documents rather than a reliable structured projects feed; projects remain disabled.
- The general BOP València and the independent state procurement platform are separate services and are outside this municipal capture.

## Live capture, 2026-12-05

Executed through `municipio.anuncios_runner.update` with manifest `_output_dir` set to the supplied evidence directory. Result: `status=ok`, 63 deduplicated notices, `truncated=false`; two official source pages visited (primary board and archive mirror). Counts: 19 current-board records plus 44 archived mirror records. All 63 source entries documented publication and end dates; these were normalized to ISO `YYYY-MM-DD`. Each record retains its title, source page URL, and official notice/document URL. No subject, category, or date filters were applied.

The full public responses used for this capture are preserved in `evidence/source_1.html` and `evidence/source_2.html`; parsed output and runner state are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The planning pages are useful references but do not establish an extractable project feed, so no project rows or coordinates are invented. Licences and schedule are disabled; missing-coordinate jitter is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_simat_de_la_valldigna` — 3 tests passed, including a non-urbanism employment notice and records distributed across multiple returned pages, with stable-ID assertions.
