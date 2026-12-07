# La Granada municipal sources

## Notice capture

The municipal [Anuncis / Edictes page](https://www.lagranada.cat/ajuntament/anuncis-edictes) identifies e-Tauler as the electronic notice publication service and links to the AOC board at [https://tauler.seu-e.cat/inici?idEns=809450006](https://tauler.seu-e.cat/inici?idEns=809450006). The [municipal transparency board entry](https://seu-e.cat/ca/web/lagranada/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) independently confirms the e-Tauler link and describes it as the source for notices and other procedures currently in process.

The adapter calls the public AOC e-Tauler list API without a search term, category, or date restriction, using the all-status setting. It follows all reported pages (25 records per page), then reads each notice detail and its published e-Tauler evidence. Attachment links point to the public document-info endpoint. The board listing includes both current and historic notices, so historic entries are part of the output.

Live capture on 2026-12-06:

- Board: https://tauler.seu-e.cat/inici?idEns=809450006
- Municipal reference page: https://www.lagranada.cat/ajuntament/anuncis-edictes
- List pages visited: 17 of 17 reported pages; page size 25.
- Notices captured: 419 unique e-Tauler IDs; 3 marked `ACTIU`, 416 marked `HISTORIC`.
- Runner state: `complete: true`, `truncated: false`.
- Published dates: 2018-11-06 through 2026-10-29. End-of-exposure dates are also present for all 419 records.
- Source metadata present for all 419: title, description, original classification/category, e-Tauler evidence URL, expediente, published file name, and at least one attachment endpoint. The source does not expose a distinct procedure field; `procedimiento` is left empty. No date was inferred.
- The raw list fields, detail response fields, and evidence key/value data are preserved in `evidence/anuncios.jsonl` under each row's `source_record`.

The official site identifies e-Tauler as its notice board; its linked AOC entry is the current-and-historic public list. The [CIDO municipal profile](https://cido.diba.cat/el-meu-municipi/8094/granada-la) is a Diputació directory with separately indexed local records and contracting material, not another e-Tauler board. The general [Butlletí Oficial de la Província de Barcelona](https://bop.diba.cat/) and the separate contracting profile are not included as feeds in the notice capture. Municipal transparency links to those services for their own purposes; this capture covers the complete municipal notice board and its archive.

## Planning output

The municipality's [Planejament urbanístic transparency entry](https://seu-e.cat/ca/web/lagranada/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) links to the Generalitat's [RPUC planning register](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html) and the [MUC map](https://dtes.gencat.cat/muc-visor/AppJava/home.do). The municipality-specific [CIDO planning publication archive](https://cido.diba.cat/normativa_local/6772737/planejament-urbanistic-ajuntament-de-la-granada) provides a reliable dated inventory of municipal planning publications and their bulletin/document links. It is captured separately as project output, not merged into the notice board.

Live local archive capture:

- Archive page visited: one complete CIDO municipal planning archive page; no next-page control or further page link was exposed.
- Records captured: 18 dated publications (10 BOPB and 8 DOGC rows), dated 2017-01-09 through 2026-05-15. All 18 expose a PDF link.
- Published phases are preserved as supplied: 12 initial approvals, 5 definitive approvals, and 1 public-exposure extension.
- Geometry is not provided by this publication archive, so coordinates and geometry remain empty and `publication_ready` is false.

No public municipal license register was verified. Licenses and schedule are disabled; missing geocodes are not jittered.
