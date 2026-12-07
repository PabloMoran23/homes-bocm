# Aitona municipal sources

## Official notice board

- The municipal site links its **Tauler d'anuncis** to the AOC e-Tauler for Aitona: <https://www.aitona.cat/> → <https://tauler.seu-e.cat/inici?idEns=2503870005>.
- The Aitona authority identifier is `2503870005`. The public authority endpoint <https://tauler.seu-e.cat/api/ens/2503870005> reports `amagarHistoric: false`; the listing therefore exposes historic records as well as current records.
- The adapter reads the unfiltered public list at `https://tauler.seu-e.cat/api/edictes` using `ens=2503870005`, locale `ca`, and pages `0` through `8` at 100 rows per page. It follows each listed record to its public detail and evidence endpoints to retain attachment IDs, expediente, and the original filename. It does not filter on classification, title, status, or date.
- The AOC API reported 892 records. The live capture visited all 9 pages and returned 892 deduplicated notices: 4 tagged `ACTIU`, 888 tagged `HISTORIC`. Publication dates were present on all 892 records and ranged from `2017-01-19` through `2026-11-19`; 878 records included a withdrawal/end date. The signed evidence included an expediente and original filename for all 892. Detail records supplied at least one document link for all 892. A distinct procedure value was not exposed in the returned records; published classifications and raw source fields are retained.
- Live output is preserved at `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The state reports `complete: true`, `rows: 892`, and `clicks: 8` (the first page plus eight further pages).
- The official municipal board rule says the electronic board is the single official board for Aitona and that public access does not require identification; see [Ajuntament rules as reproduced in the official municipal board system](https://media.seu-e.cat/acteca/2503870005/2017/b103c233-32f0-4880-a4c0-144fb48cb8f2/20170202%20acta.pdf#page=14). The authority's presentation in [Seu-e](https://seu-e.cat/ca/web/aitona) also exposes a separate transparency page, [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/aitona/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis), which links to this same AOC board.

The general [Butlletí Oficial de la Província de Lleida](https://ebop.diputaciolleida.cat/) and the separate [public procurement platform](https://contractaciopublica.cat/) are useful additional sources, but they are not dedicated municipal-board mirrors; neither is included in this capture or treated as a gap.

## Planning and other feeds

The municipal transparency page for [urban planning](https://seu-e.cat/ca/web/aitona/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) links to the Generalitat's [RPUC planning register](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=25038&reqCode=cerca) and [MUC map viewer](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=25038&set-locale=ca). The linked RPUC has a public REST listing filtered by Aitona's INE code: <https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=25038&idioma=ca&cercaPublic=true&firstRecord=1&rpp=10>. It reports 27 records across three pages. The adapter follows each entry to its public detail, retains publication/approval dates and document links when returned, and preserves each record's RPUC municipality field (some records are area-wide plans listed under another municipality). This remains separate from announcement capture. Geometry is empty because the feed does not supply project geometry. No public municipal licence register or schedule source was verified; both remain disabled.

## Validation

- `python -m unittest municipio.test_aitona`: 3 tests passed using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.
- Live capture used `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory. Result: `status=ok`, 892 rows, 8 further-page requests, `truncated=false`.
- A separate live RPUC adapter read returned 27 project records across 3 pages; 25 records had publication dates and 24 had approval dates. The check wrote to `/tmp/aitona-rpuc-projects.jsonl`, not the announcement evidence directory.
