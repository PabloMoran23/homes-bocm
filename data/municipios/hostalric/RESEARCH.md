# Hostalric municipal sources

## Official notices

The municipal transparency index identifies the official **Tauler d'edictes i anuncis** and links to the AOC e-Tauler. Its live public endpoint is [Hostalric e-Tauler](https://tauler.seu-e.cat/inici?idEns=1708340003); the index entry is [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/hostalric/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). The e-Tauler public API returns unfiltered pages for both active notices (`state=1`) and its historical archive (`state=2`). Each notice detail provides its official detail page, source description and classifications, document-info references, and a public signed-evidence endpoint. The adapter follows both listing states to their reported final page, deduplicates by the stable AOC notice ID, and retains document/evidence links. It does not filter by topic or publication date.

Live read on 2026-12-07:

- 9 listing pages requested: 1 active page (14 notices) and 8 archive pages (763 notices); the API's 100-item page size was used.
- 777 unique notices captured; 777 explicit publication dates (2018-11-12 through 2026-11-30), 768 explicit end dates (2018-12-10 through 2026-12-22), 777 original filenames, 777 detail document references, and 777 signed-evidence links.
- 405 notices carried a subject classification in the public detail response. Original classification records are retained. Procedure is not separately exposed by the board. The evidence responses exposed filenames but no expediente value in this capture.
- `anuncios_state.json` reports `complete: true`; there were no failed listing/detail/evidence requests. Capture evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The AOC board is the municipal capture scope. Hostalric's general [Butlletí Oficial de la Província de Girona](https://www.ddgi.cat/bop/) and its separate [contracting profile](https://contractaciopublica.cat/) are useful links but are not dedicated municipal-board archives, so they are not added as parallel feeds.

## Planning and other feeds

The municipal [urban-planning index](https://seu-e.cat/ca/web/hostalric/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) documents the POUM and links to the Generalitat's [RPUC](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html) and [MUC](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=17083&set-locale=ca). The RPUC is the official register of in-force planning instruments; the municipal index also exposes the dated item “Pla Especial Urbanístic de transformació d'ús d'equipaments de la parcel.la d'equipaments municipal situada al carrer Sieira Sanmartin” (updated 2023-03-24). The adapter emits this verifiable municipal plan record as the normal project output. It does not claim parcel geometry or a complete historic project inventory.

The municipality has not been verified to publish a complete public register of granted building or activity licences; `licencias.enabled` is false. No municipal meeting-schedule feed was configured; `schedule.enabled` is false. Missing coordinates are not jittered.

## Implementation and verification

The notice adapter uses the public AOC JSON endpoints and official detail/evidence links; no authentication or write operation is used. It marks results truncated if either listing state or any individual detail/evidence read fails. Tests cover a non-urbanism budget notice, original category/date retention, and pagination across both states.

Verified with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_hostalric` (3 tests passed), and a live `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/` (777 rows, complete, not truncated).
