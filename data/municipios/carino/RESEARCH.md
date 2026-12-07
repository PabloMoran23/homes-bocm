# Cariño: notice board research

## Official sources and scope

- Municipal electronic notice board: <https://sede.concellodecarino.gal/sxc/es/informacion/tablon/>. This is the official Cariño SXC board. The page footer identifies the platform as operated by the Deputación Provincial da Coruña; it is a dedicated municipal board, so it is in scope.
- Each notice has an official detail page under `https://sede.concellodecarino.gal/sxc/es/informacion/tablon/{year}/...html`. The detail pages provide the original department/category, notice text, expediente where present, and linked documents.
- The board's date form searches published notices, including older notices not shown in the unfiltered first view. The adapter queries 1900 through the capture date and subdivides a date interval when the response has 10 or more records (the observed result-page cap). It follows any exposed pagination links, deduplicates by official detail URL, and reads all detail pages. It has no subject, category, or date exclusion.
- The board links to the municipality's [Perfil do contratante](https://www.concellodecarino.gal/perfil-do-contratante/) and to the general [BOP da Coruña](https://bop.dacoruna.gal/). They are separate procurement and provincial-gazette services, not dedicated Cariño board archives, so neither is reported as a gap in municipal notice-board capture. The municipality homepage also publishes news, which is not presented as a municipal notice gazette.

## Live capture

On 2026-12-07, `municipio.anuncios_runner.update` wrote the capture to `evidence/` using the required local batch virtual environment.

- Result: `status=ok`, 10 notices, `truncated=false`, state `complete=true`.
- Pages/requests visited: 21 total (11 date-filter listing requests and 10 notice-detail pages); the runner state records 20 clicks after its initial request.
- Date filters covered 1900-01-01 through 2026-12-07. The requests split at 1963-06-20, 1995-03-15, 2011-01-25, and 2019-01-01 when a range returned a full 10-record page. All detail pages returned successfully.
- Published dates are explicitly shown for all 10 notices, from 2021-10-06 to 2026-12-02. The capture has 10 titles, 10 original categories, 10 detail-page descriptions, 9 expediente values, and 20 official document links (notice documents and publication certificates). No end dates or separate procedure values were exposed in the captured listing/detail pages.
- Captured categories include Secretaría, Servicios Generales, and Recaudación. Non-urbanism matters, including the 2021 vehicle/tax notice, jury-candidate notice, payroll/calendar notices, grant notices, and the 2026 Concilia notice, were retained.
- Per-notice URLs, available metadata, and attachment URLs are preserved in `evidence/anuncios.jsonl`; capture state is in `evidence/anuncios_state.json`.

The public [PXOM page](https://www.concellodecarino.gal/normativa/pxom/) describes the plan approved in 2000 and links to plan/cartography documents. The municipal [Plan Especial page](https://www.concellodecarino.gal/normativa/plan-especial-de-proteccion-e-rehabilitacion-do-casco-vello-de-carino/) is a static plan resource. These are useful planning references but do not expose an updated inventory of active urban-planning projects or dated project records. Therefore `proyectos.enabled=false`; urbanism notices published to the electronic board remain included in the notice capture. No project, licence, schedule, or geometry records were inferred.

## Verification

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_carino` — 2 tests passed. Tests cover a non-urbanism notice and following a two-page listing.
- Live board capture via `municipio.anuncios_runner.update` — 10 notices, complete, not truncated.
