# El Palau d'Anglesola — INE 25158

## Official notice sources

- Municipal home: https://www.elpalaudanglesola.com/ — links to the electronic seat.
- Current municipal notice board: https://elpalaudanglesola.eadministracio.cat/board/ — the town's official Gestiona board. The shared `municipio.gestiona_board.read_board` reader uses its Wicket session and follows its “Mostrar més” pagination.
- Official AOC e-TAULER archive: https://tauler.seu-e.cat/inici?idEns=2515810007 — linked by the municipality's [transparency notice-board page](https://seu-e.cat/ca/web/elpalaudanglesola/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). The public application data endpoint is `https://tauler.seu-e.cat/api/edictes`.

The adapter returns the deduplicated union of both official sources and retains each source's notice URL, original category/procedure metadata, and attachment-information URLs. The attachment API resolves to a short-lived signed file URL when opened; the stable public API URL is retained. The e-TAULER `id_edicte` and Gestiona document UUID provide stable source-specific IDs.

## Live capture

Captured on 2026-12-06 using public read-only HTTP requests and `municipio.anuncios_runner.update`, with `manifest._output_dir` set to this directory's `evidence/` folder.

- Gestiona board: HTTP 200; one listing page, 4 notices, 0 “Mostrar més” clicks. All four include title, description, expediente, procedure, category and an explicit publication date. Publication dates range 2025-01-23 to 2026-12-04. The source does not expose an end date for these records.
- e-TAULER archive: HTTP 200; page indexes 0–7 (8 pages), 10 rows per page except the final 6, 76 total. The endpoint reports `totalEdictes: 76`; all 76 records carry the original `HISTORIC` tag. The detail endpoint was read for each record. All have a title, description, publication date, and withdrawal date; 70 have a document-type category, all include a provenance/procedure classification, and 155 document/diligence attachment links were exposed. Publication dates range 2018-11-20 to 2020-01-23; withdrawal dates range 2018-12-20 to 2020-12-31.
- The union contains 80 notices: 4 from Gestiona and 76 from e-TAULER. Overall publication dates range 2018-11-20 to 2026-12-04. The runner state records `complete: true`, 80 rows and 7 archive page advances. No filters by subject, category or date are applied.
- Source evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The JSONL retains source hosts in `sede`, all published dates as ISO dates, categories/procedures as exposed, and public source/document links.

The official e-TAULER public archive returned only entries tagged historical; the active notice list is captured from the municipal Gestiona board. The broad BOP de Lleida and the separate public-procurement platform are not municipal-board mirrors, so they are not included or treated as missing board coverage.

## Planning and other feeds

The municipal site exposes an informational acoustic-capacity map, but the reviewed pages and public WordPress search did not expose a reliable, current planning-project register or feed. Planning notices remain included in the notice capture. Accordingly, `proyectos.enabled` is false and no project rows are claimed. No public register of granted licences was verified (`licencias.enabled: false`). Scheduling is disabled and missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_palau_d_anglesola`: 3 tests passed. Tests cover a non-urbanism notice, two-page archive pagination, stable IDs, attachment links, dates, and a missing-page truncation case.
- Live `anuncios_runner.update`: `status=ok`, 80 rows, `truncated=false`.
