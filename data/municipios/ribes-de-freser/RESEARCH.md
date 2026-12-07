# Ribes de Freser — INE 17145

Research and live capture: 6 December 2026.

## Notice sources and coverage

The municipal homepage links directly to the AOC e-TAULER for entity `1714500000` (`https://tauler.seu.cat/inici.do?idens=1714500000`). The public API `https://tauler.seu-e.cat/api/edictes?ens=1714500000&locale=ca&size=100&page=0` exposes the full public archive. The adapter followed pages 0–5 (100 records per page except the last page, with 45), confirmed `totalPages=6`, and fetched each notice's public detail endpoint. It also retains the public evidence/document endpoint for every notice.

The capture returned **545 e-TAULER records**: 19 tagged `ACTIU` and 526 tagged `HISTORIC`. All 545 have a publication date, source description and source classification; 541 also have a withdrawal date. Dates in the records run from `2018-09-12` through `2026-12-04`; documented withdrawal dates run from `2018-12-12` through `2028-03-24`. No detail request failed. The source returned no separate procedure or expediente references for these notices. Records remain pending classification in the shared pipeline.

The municipal website also exposes a dedicated [Edictes BOP page](https://ajribesdefreser.cat/seu-electronica/edictes/) that mirrors BOP Diputació de Girona notices and links each published PDF. The page had 10 entries and no next-page or archive control at capture time. All 10 were retained, including the displayed ADIF notice referring to works near Ribes de Freser; no category or date filters were applied. The available mirror provides BOP issue and notice numbers in its descriptions, but no publication dates. The general BOP Girona archive is a separate provincial gazette and is not included as a municipal feed.

The live adapter run through `municipio.anuncios_runner.update` wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: **555 unique output rows** (545 e-TAULER archive records plus 10 BOP mirror entries), 7 pages visited (6 archive pages and the one BOP mirror page), `truncated=false`, `complete=true`. The source-specific IDs are stable; the two current lists had no exact duplicate title/document rows. Output dates are ISO `YYYY-MM-DD`; dates absent from the source remain empty. All 555 captures are marked `clase: pendiente`.

## Planning and other feeds

The municipal [Planejament urbanístic page](https://seu-e.cat/ca/web/ribesdefreser/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) links the official [Registre de planejament urbanístic de Catalunya (RPUC)](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=17145), the Mapa Urbanístic de Catalunya, and a published instrument, “Modificació dels PAU R rb1 i R rb2 de Ribes de Freser (2023).” The project adapter preserves the linked municipal instrument as one project record. The source provides no documented approval/publication date or linked geometry for that record, so both remain empty. Licences and schedules are disabled; no public concession register or schedule was verified. `geocode.jitter_missing` remains false.

The board and planning pages were publicly readable. No pages failed, repeated, or hit the adapter page cap. The BOP mirror exposes only its current 10-item list and does not expose an archive or pagination control; this is recorded as a source limitation, while the e-TAULER itself supplies its own full public archive.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ribes_de_freser -v` passed 4 tests, including a non-urbanism subsidy notice and multi-page archive/mirror pagination. The project record was separately written to `evidence/proyectos.jsonl`; it has no invented date or geometry and is not marked publication-ready.
