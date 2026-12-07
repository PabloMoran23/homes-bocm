# Vilanova de Bellpuig

## Official notice sources

- The municipal site’s [Tauler d'anuncis](https://www.vilanovadebellpuig.cat/informacio-oficial/tauler-danuncis) redirects to the AOC e-TAULER for entity `2524830008`.
- The municipal [Seu-e Tauler d'edictes i anuncis page](https://seu-e.cat/ca/web/vilanovadebellpuig/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) links to the same board. It is an informational mirror, not a second list.
- The captured [AOC e-TAULER](https://tauler.seu-e.cat/inici?idEns=2524830008) exposes the complete current list and a historical archive through its public API. The reader explicitly requests active and historical states without subject, category, or date filters, then follows every API-reported page. IDs are prefixed with the source and municipality and use the stable e-TAULER notice ID.
- The board also provides notice detail, signed evidence and document-info endpoints. Evidence identifies the published file name and expediente. Document-info URLs are retained as attachment links; the AOC endpoint resolves them to public, time-limited document URLs when opened.

## Live capture

Captured with `municipio.anuncios_runner.update` on 2026-12-06. The manifest output directory was pointed at `evidence/` as requested.

- Listing pages: 19 total (active state: 1 page; archive state: 18 pages; 17 continuation pages after the two initial list pages).
- Notices: 436 deduplicated (2 marked `ACTIU`; 434 marked `HISTORIC`). The API-reported pages were all visited; runner state reports `complete: true`, `truncated: false`.
- Dates: all 436 have a published date, from `2018-04-24` through `2026-11-17`. 434 have an explicit withdrawal/end date, from `2019-01-01` through `2026-12-21`. Dates are copied from AOC fields; no dates were inferred.
- Metadata: original AOC classification values, including the source concepts/categories/subcategories, are retained on all 436. All 436 have descriptions, expediente values from signed evidence, and file/document information. The API does not expose a distinct procedure field, so `procedimiento` remains empty rather than reusing the expediente.
- Evidence: `evidence/` contains all 19 raw list page responses, 436 raw detail responses, 436 signed evidence XML responses, plus the runner’s `anuncios.jsonl` and `anuncios_state.json`.
- Non-urbanism coverage was verified in the capture; it includes employment, finance, public notices, and other source categories without filtering.

The municipal site and Seu-e point to the same AOC board, so there is no second dedicated municipal mirror to union. The general [Butlletí Oficial de la Província de Lleida](https://bop.diputaciolleida.cat/) and the separate [public procurement portal](https://contractaciopublica.gencat.cat/) are useful official services but are not dedicated notice-board archives; neither is represented as a missing board feed here.

## Planning and other feeds

The municipal [urban-planning information page](https://www.vilanovadebellpuig.cat/informacio-oficial/informacio-urbanistica) links its POUM to the official [RPUC record 261282](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/261282). That verified planning instrument is retained in normal project output without an inferred date or geometry. RPUC is the official Catalan planning registry; it is not an announcement board.

No reliable public register of granted building/activity licences was found, so `licencias.enabled` is false. `schedule.enabled` is false because no verified municipal publication schedule feed was found. Missing-coordinate jitter remains disabled.
