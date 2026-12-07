# Font-rubí: official municipal sources

## Municipal notices

- The town's [Tauler d'anuncis](https://www.font-rubi.org/ajuntament/transparencia/tauler-danuncis) identifies the AOC e-Tauler as the certified electronic notice board and links to entity `808500000`.
- The municipal [transparency notice-board page](https://seu-e.cat/ca/web/font-rubi/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) links to the same e-Tauler. It is a duplicate route, not a second board.
- The dedicated official mirror is [AOC e-Tauler for Ajuntament de Font-rubí](https://tauler.seu-e.cat/inici?idEns=808500000). The SPA exposes the public list and detail services at `https://tauler.seu-e.cat/api/edictes` and `https://tauler.seu-e.cat/api/edictes/{id}?ens=808500000&locale=ca`; the per-notice signed evidence is at `https://tauler.seu-e.cat/api/edictes/{id}/evidencia?ens=808500000`.

The adapter reads the e-Tauler without category, subject, state, or date filters. Its unfiltered API includes the public historical archive (`amagarHistoric: false` on the entity record); both active and historic notices are retained. For each listing record it reads the official detail and evidence endpoints, preserving the original classifications and tags, description, explicit publication and withdrawal dates, expediente and published filename when stated in the evidence XML, the official notice URL, references, attachments, and document/evidence links. IDs are namespaced stable hashes of the official e-Tauler entity and notice IDs. A detail or evidence failure marks the result truncated while retaining list data.

The Diputació de Barcelona's general BOPB and its own notice board are separate provincial sources; they are not Font-rubí municipal boards. The independent procurement profile is also outside this capture. Their omission is not a gap in the municipal board.

## Live capture

The required local capture was run on 2026-12-06 with `municipio.anuncios_runner.update` after setting `manifest._output_dir` to the job's `evidence/` directory. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Capture result: `status=ok`, 519 notices, `truncated=false`, state `complete=true`; all records were left `clase=pendiente` for shared classification.
- Listing pages: 52 pages visited (API page indices 0–51, 10 entries per page), as reported by the source. The public archive returned 514 `HISTORIC` and 5 `ACTIU` entries.
- Documented metadata: all 519 records have explicit publication dates (2018-10-18 through 2026-11-16), withdrawal dates (2018-12-18 through 2027-01-31), original category, description, expediente and published filename. 461 expose a procedure/subcategory. The capture has 1,033 document/evidence links and 2 explicit attachment links; the API returned no separate references. Most common original category strings include `Recursos Econòmics / Interna - Àrea de gestió` (82) and `Interna - Àrea de gestió / Recursos Econòmics` (77). Missing optional procedure values remain empty.
- Detail/evidence pages: one detail endpoint and one official evidence endpoint were visited per notice (519 each); none failed. Evidence records are signed XML from AOC, and their stable public URLs are retained.
- Partial coverage: none observed. The source returned the full page count and all detail/evidence requests completed; runner state reports `complete=true`.

## Planning and other feeds

- The municipal [Urbanisme page](https://www.font-rubi.cat/tramits/urbanisme) explicitly directs users to the [Generalitat's RPUC planning register](https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/llistatResultats) for all planning files. The municipal transparency page also links to the RPUC and MUC. RPUC is the verified official planning feed, so `proyectos.enabled` remains true and the adapter emits a separate, non-geocoded planning-register record; this is not mixed into notice capture.
- Planning page and the official [RPUC description](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/) establish access to active planning instruments and their documents. This adapter does not claim that a project footprint or execution geometry is available.
- `licencias.enabled` remains false because no public granted-licence register was verified. `schedule.enabled` remains false because no relevant public municipal schedule feed was verified. Missing geocodes are not jittered.
