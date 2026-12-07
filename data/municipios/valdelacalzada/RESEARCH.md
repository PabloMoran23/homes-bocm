# Valdelacalzada — INE 06901

## Official notice coverage

The official municipal site links its **Sede y tablón** to the Gestiona sede:
https://www.valdelacalzada.es/wp/ → https://valdelacalzada.sedelectronica.es/info.0.
The notice list is https://valdelacalzada.sedelectronica.es/board/. It responded
HTTP 200 and exposed a “Mostrar más” Wicket page. The shared Gestiona reader
visited the initial board page and followed one AJAX page (2 pages total). It
returned **18 notices**, `truncated: false`; all 18 retain the source category
“Anuncios” and the source procedure. IDs use the Gestiona host plus the published
document UUID. Each record links to its official preview-document page, which
serves the notice document.

Live capture was run 2026-12-06 through `municipio.anuncios_runner.update` with
`manifest._output_dir` set to this directory's workspace `evidence/`. It wrote
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; state says
`complete: true`, 18 rows, 1 click. All rows remain pending classification.
The source explicitly gave publication dates on 16 records, from 2020-07-24 to
2026-11-30; two records had no parsed publication date, which remain undated.
No dates were inferred. Original procedures represented include generic
procedure (9), personnel selection (3), fiscal ordinance approval/modification
(2), subsidy requested from another administration (2), patrimonial contracts
(1), and judicial actions (1). The capture includes non-urbanism material such
as water-service notices, employment and jury lists, meeting notices, and
subsidy-related notices. No subject or date filters are applied.

The board itself offers no separate archive link or date/category filter; its
“Mostrar más” control was followed to the end. The municipality's homepage also
links to the sede transparency portal at
https://valdelacalzada.sedelectronica.es/transparency. Its “Urbanismo, obras
públicas y medio ambiente” section is a transparency document category (7 items
shown), not a second notice board or a verified, complete planning/project
inventory. It was not merged into the public-notice capture. No dedicated
municipal gazette/archive hosted by the Diputación was found. The general BOP de
Badajoz is a separate provincial gazette and is outside this municipal-board
capture; it is useful for wider publication research but is not reported as a
missing board feed.

## Planning and licences

`proyectos.enabled: false`: the inspected municipal pages did not provide a
verified, complete public planning/project feed with individual project
records. The notice board remains the source for published planning notices.
`licencias.enabled: false`: no public register of granted licences was
verified. `schedule.enabled: false`, and `geocode.jitter_missing: false`.

## Validation and evidence

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_valdelacalzada` passed 2 deterministic tests. They
cover a non-urbanism notice, following a second board page, and preserving an
undated source record without inventing a date. The live runner capture returned
`status: ok`, 18 rows, one click, and no truncation.
