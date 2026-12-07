# Cruïlles, Monells i Sant Sadurní de l'Heura

## Official notice sources

- The municipal site's [Tauler d'edictes i anuncis](https://www.cmss.cat/ca/) links to the AOC e-TAULER for entity `1790110007`: <https://tauler.seu.cat/inici.do?idens=1790110007>.
- The municipality's [Seu-e notice-board description](https://seu-e.cat/ca/web/cruillesmonellsisantsadurnidelheura/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) identifies the page as the municipal board for current edicts, announcements and other procedures. The board is an AOC-hosted dedicated municipal mirror.
- The public board is a JavaScript application backed by `https://tauler.seu-e.cat/api`. The capture posts to `/api/edictes` with `ens=1790110007`, `locale=ca`, `size=100`, sort `dataPublicacioEfectiva,desc` and `state=0`. The board's own API distinguishes `state=1` (current) from `state=2` (historic); `state=0` returned their combined, unfiltered list. Each returned notice is enriched from `/api/edictes/{id}?ens=1790110007&locale=ca`, and its official evidence XML is read from `/api/edictes/{id}/evidencia?ens=1790110007`. Public attachment URLs are resolved through `/api/documents/{uuid}/info?ens=1790110007` where attached.
- The municipality's [Tauler d'edictes i anuncis page](https://seu-e.cat/ca/web/cruillesmonellsisantsadurnidelheura/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) and municipal homepage expose the same AOC board, not a second list. No separate municipal gazette or archive mirror was found. All historic notices are available directly in the board's historic state and included here.
- The municipal [profile of the contractor](https://www.seu-e.cat/ca/web/cruillesmonellsisantsadurnidelheura/govern-obert-i-transparencia/contractes-convenis-i-subvencions/relacio-de-contractes/licitacions-en-tramit-perfil-de-contractant) links a separate procurement service; it is not a notice-board mirror and is outside this capture. The general [BOP de Girona](https://www.ddgi.cat/bop/) is likewise a provincial gazette, not a dedicated municipal issue archive, and is not included.

## Live capture and coverage

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory on 2026-12-06. The capture completed successfully with `truncated=false` and `complete=true`.

- List pages visited: 4 (`page=0` through `page=3`, 100 rows per page); 3 page transitions. The API advertised 363 results and all 363 unique records were returned.
- Notice records: 363 total, including 24 `ACTIU` and 339 `HISTORIC`. No filters by subject, category or date were applied.
- Publication dates: all 363 are explicitly dated, from `2018-11-07` to `2026-11-13`. The board documents end dates for 339 records; 24 have no end date. No date was inferred.
- Source metadata: original AOC classifications/procedure metadata and descriptions are retained. The API supplied a classification category for 326 records and no subject category for 37. Evidence XML supplied an expediente and source filename for all 363.
- Attachments: 88 attachment links across 58 notices; records without attachments retain an empty list. Notice detail links, detail API URLs and evidence XML URLs are preserved in each record. IDs are stable hashes of the AOC entity and notice ID.
- Non-urbanism coverage is verified in the live capture, including public employment, plenary records, ordinances and economic notices; the parser test also asserts a human-resources notice is kept.
- Evidence files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning and other coverage

The municipal [Urbanisme page](https://www.cmss.cat/ca/serveis-ajuntament/urbanisme/) links the Catalan planning registry (RPUC) and the named [Pla parcial urbanístic del sector SUP CR3 de Cruïlles](https://www.cmss.cat/ca/pla-parcial-urbanistic-del-sector-sup-cr3-de-cruilles/). That municipal record explicitly says the plan received provisional approval on `2021-04-29` and links its signed project PDF. `proyectos.enabled` is true; the adapter emits this single verified planning record separately from notice capture, with `publication_ready: false` and no invented geometry. The RPUC application is linked as the official register, but was not verified as a stable municipal feed for a complete project inventory. No public awarded-licence register was verified, so `licencias.enabled` is false. No municipal event schedule was configured.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cruilles_monells_i_sant_sadurni_de_l_heura` passes (3 tests), covering non-urbanism notice retention, multi-page union/pagination, and the explicit project approval date/document. A live `backfill_proyectos` capture returned one record; `evidence/proyectos.jsonl` preserves its `2021-04-29` approval milestone, source page and signed PDF link, with geometry left null.
