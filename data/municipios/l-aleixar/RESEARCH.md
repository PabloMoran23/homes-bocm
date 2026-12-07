# L'Aleixar — research and capture

## Official sources

- Municipal e-TAULER (AOC), including its public historic archive: https://tauler.seu-e.cat/inici?idEns=4300750006
- The municipality identifies this as its official electronic notice board and recognizes the AOC endpoint as part of its electronic office: https://seu-e.cat/ca/web/aleixar/estructura-i-certificats-digitals
- The municipal transparency page also links to the notice board: https://seu-e.cat/ca/web/aleixar/govern-obert-i-transparencia/accio-de-govern-i-normativa
- The town website links its electronic office from its general information page: https://www.aleixar.altanet.org/informacio-general

The official board is the AOC e-TAULER application, not Gestiona. Its public API exposes list pages, per-notice detail pages, source classifications, descriptions, publication and withdrawal dates, and active/historic state. The notice detail page is retained as each record's source URL, where the associated documents and evidence are linked. The reader requests the default full list and the explicit active list, then deduplicates by the stable notice identifier. It traverses every page without category, subject, or date filtering. The board reports `amagarHistoric: false` for this authority.

## Live capture

Capture performed through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.

- Result: `ok`; 330 unique notices; 15 list-page requests; `truncated: false` / state `complete: true`.
- The default full list returned 330 notices over 14 pages at 25/page. The explicit active list returned the active subset on one page. Deduplicated state counts: 326 historical and 4 active.
- Publication dates are present for 330/330 notices and span 2015-04-13 through 2026-11-18. Withdrawal dates are present for 321/330.
- Descriptions are present for 330/330. Original classifications/categories are present for 330/330; a classification subcategory (preserved as procedure metadata) is present for 296/330.
- Each notice has an absolute public detail URL. Associated documents/evidence are exposed from those detail pages.
- Evidence output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

No municipal-only urban-planning register with a complete, reliable publication inventory was verified. The municipal website provides Normes Subsidiàries and isolated planning documents, but those do not establish an ongoing project feed. Accordingly `proyectos.enabled` remains false. Licensing and schedules are disabled. The independent Catalan procurement profile is outside this municipal notice-board capture; no general provincial gazette is treated as a missing municipal feed.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_l_aleixar` passes. The deterministic tests cover a non-urbanism employment notice, two-page pagination, deduplication, and partial-page failure handling.
