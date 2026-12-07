# Avinyó: public notices and planning research

## Official announcement sources

- The municipal [Tauler d'anuncis](https://www.avinyo.cat/serveis-i-tramits/tauler-danuncis) links directly to the AOC e-TAULER for municipal entity `801210007`: [public board](https://tauler.seu-e.cat/inici?idEns=801210007).
- The board is a public React application backed by the official AOC API. The adapter reads `https://tauler.seu-e.cat/api/edictes?ens=801210007&locale=ca&page=N`, then each notice's public detail endpoint and document info endpoints. The API list exposes page number, total pages, publication/withdrawal dates, original classifications, text and status; detail records expose the published notice, diligence and attachments.
- The board's [RSS feed](https://tauler.seu-e.cat/api/rss?ens=801210007&locale=ca&page=1) is a useful current-notice feed. It reports 12 entries; the e-TAULER list API also exposes historic entries and is the capture source.
- The Avinyó [transparency portal board entry](https://seu-e.cat/ca/web/avinyo/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) describes the municipal board and points to AOC; it is not a second announcement list.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`. The preserved result is `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Capture time: `2026-12-06T04:43:48.549384+00:00`.
- Visited pages 0 through 59 (60 pages; 10 entries per page), and fetched detail records for the listed notices.
- Captured 600 unique notices: 12 marked `ACTIU`, 588 marked `HISTORIC` by the source. No subject, category or date filters were applied.
- Publication dates are present for 600/600 records, from `2019-12-19` through `2026-12-03`. Exposure end dates are present for 600/600, from `2020-01-14` through `2027-01-12`.
- Original AOC classifications are retained for 600/600. The title and description are present for all 600. Detail pages supplied 1,550 stable document-info links across the capture. The API does not expose a distinct procedure or expediente field in these detail/list records.
- `complete` is `false` and the adapter returns `truncated: true`: the public list reports exactly 600 entries over 60 pages, which is the reader's observed 600-entry ceiling. The 600 returned records are usable, but the service does not establish whether older archived records exist beyond that limit.

## Planning feed

The municipal [urban-planning information page](https://www.avinyo.cat/serveis-i-tramits/informacio-urbanistica) links to the official Generalitat [Registre de planejament urbanístic de Catalunya (RPUC)](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html). Its public registry endpoint returned 30 search results for the Avinyó query, 22 identifying Avinyó as municipality. These include the POUM and recorded amendments/plans. The adapter emits 22 exact-municipality records to `evidence/proyectos.jsonl`, with the registry record URL and explicitly supplied registry date; it leaves geometry and publication dates empty when the registry does not provide them. Planning output is not mixed into announcements.

Other useful official services include the [BOPB](https://bop.diba.cat/) and the [Catalan public procurement platform](https://contractaciopublica.cat/). The former is a general provincial gazette, and the latter is a separate procurement service; neither is a dedicated Avinyó board or archive, so neither is part of this municipal-board capture.

## Coverage settings

Licences and scheduled works remain disabled because no public municipality-wide registers were verified. Missing geocodes are not jittered. The e-TAULER historical ceiling is the known announcement coverage gap; a future API limit increase or an official archive endpoint beyond the 600 records should be added to the adapter's source union.
