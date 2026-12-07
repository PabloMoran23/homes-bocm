# Rábade (27056): source research and capture evidence

## Official municipal notices

Primary source: [Taboleiro de anuncios da sede electrónica do Concello de Rábade](https://rabade.sedelectronica.gal/board).

The endpoint returned HTTP 200 on 2026-12-06. One board page was visited. It contains a search form and a single `AdvertisementBoardListPanel` table with five current notices; the rendered page has no next-page control, archive link, or older-notice list. The adapter follows explicit next-page controls (including Wicket AJAX links) if they appear in later responses, deduplicates by the stable document UUID, and reports page failures or loops as truncated. Current capture: 5 records, 0 pagination clicks, `truncated=false` / `complete=true` for this board page. Raw response evidence is saved in `evidence/rabade-board-page-1.html`; the runner output is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

Captured public board fields include official source/document URLs, the source title, expediente, procedure, original category, description, and publication date. All five rows link to a public `/preview-document/<UUID>` document page; the records preserve those stable preview URLs in `url` and `adjuntos`. Board publication dates, as displayed by the official page, are:

| Published | Title | Original category | Procedure | Expediente |
| --- | --- | --- | --- | --- |
| 2026-11-13 | ANEXO II Solicitude de participación | Anuncios | Seleccións de Persoal e Provisións de Postos | 730/2026 |
| 2026-11-09 | 056-RÁBADE listado número de electores | Anuncios | Procedemento Xenérico | 1/2026 |
| 2026-10-15 | BOP 15-10-26 BASES ADMINISTRATIVO CONTABILIDADE | Emprego Público | Seleccións de Persoal e Provisións de Postos | 730/2026 |
| 2024-12-27 | Lista definitiva candidatos a xurado | Anuncios | Procedemento Xenérico | 132/2024 |
| 2022-10-20 | 07 Plan de prevención, detección, corrección y persecución del fraude RÁBADE | Anuncios | Procedemento Xenérico | 332/2022 |

No date was added when the board did not provide one. These captures remain `clase: pendiente` for the shared classification pipeline.

The portal home page at [https://rabade.sedelectronica.gal/info.0](https://rabade.sedelectronica.gal/info.0) also surfaces the same board and sample notices. It is not a separate archive. The portal exposes a Perfil de contratante link to the independent Contratos de Galicia service; procurement notices there are outside this municipal-board capture. The general [BOP de Lugo](https://deputacionlugo.gal/gl/bop) is also a separate provincial gazette, not a Rábade-dedicated board or issue archive, so it is not included. Official selection documents hosted by Deputación cite the electronic sede board URL as the digital notice board. No dedicated Deputación-hosted Rábade board was found.

Official publications refer to the municipal website `https://www.rabade.org`, but requests to its root failed with connection refused during this research. Searches for a distinct Rábade board/archive on that domain and on Deputación returned no verifiable endpoint. The accessible sede board is the alternative expressly named in official municipal selection documents as the electronic notice board. The municipal site failure is recorded as a site availability limitation; no second public notice list could be verified there.

## Planning feed and project output

A separate active planning feed is available in the Xunta de Galicia [Plans en tramitación](https://medioambiente.xunta.gal/en-curso) register. Its Rábade entry is expediente `2568/2023`, “Plan xeral de ordenación municipal do concello de Rábade”, category “Plan Xeral de Ordenación Municipal”. Its official detail link is preserved in the project row. The entry is explicitly in progress; the feed row provides no publication date or geometry, so both remain empty. A live response was inspected and preserved at `evidence/rabade-xunta-planning-feed.html`. The host's certificate chain failed validation in this runtime; the adapter tries normal HTTPS validation first and only uses the same official HTTPS host with certificate verification disabled as a fallback. SIOTUGA also lists Rábade's existing PGOM, but the in-progress Xunta register is the verified feed used for the normal project output.

No public licence register was verified. `licencias.enabled` and `schedule.enabled` remain false; missing-coordinate jitter is disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_rabade` passes all 3 tests. Tests cover a non-urbanism notice, two-page pagination with deduplication, and planning feed metadata. A live `municipio.anuncios_runner.update` run wrote 5 notices to the evidence directory and reported `status=ok`, `clicks=0`, `truncated=false`.
