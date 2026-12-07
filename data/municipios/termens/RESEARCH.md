# Térmens — capture research

## Official announcement sources

- Municipal electronic notice board: <https://termens.eadministracio.cat/board/>. The official seat home at <https://termens.eadministracio.cat/info.0> links to “Tauler d'anuncis”. The public page was reachable and its Gestiona table explicitly returned the empty-table state (“No s'han trobat elements”) during the live capture on 2026-12-06. It is read with the shared `municipio.gestiona_board` reader.
- Dedicated municipal e-TAULER mirror: <https://tauler.seu-e.cat/inici?idEns=2522060009>. The municipal seat landing page at <https://seu-e.cat/ca/web/termens> links to this board. It provides public list pages through <https://tauler.seu-e.cat/api/edictes?ens=2522060009&locale=ca&page=1> and notice detail/document references through the corresponding `/api/edictes/{id}?ens=2522060009&locale=ca` endpoint. The adapter captures the unfiltered union of the active board and this archive; unrelated provincial gazettes and the independent procurement platform are outside this municipal capture.
- The town website's procedures page <https://www.termens.cat/ajuntament/tramits> identifies the historical electronic board through November 2019. It does not expose a separate current announcement inventory.

## Live capture and coverage

The requested `municipio.anuncios_runner.update` run wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` using `manifest._output_dir` set to the evidence directory. The capture made 22 next-page transitions and read 219 distinct e-TAULER notices. All 219 have source titles, descriptions, explicit publication dates, and original classification/catalog fields; 171 have an explicit withdrawal/end date, 118 have a published subcategory/procedure, and document evidence references are available for the records. The API list provided no expediente field. Publication dates range from 2018-09-21 to 2026-08-13. Categories include internal management, agreements, publication, ordinances/regulations, finance, personnel, property, procurement, environment, and urban planning; no category or date filter is applied.

Partial coverage is flagged: the API advertises `totalEdictes: 229` and 23 pages, but pages 1–22 yield 219 distinct records (page 22 has 9 records) and page 23 is empty. The page count and declared total therefore disagree with the accessible records; the adapter marks the result `truncated` and the saved state `complete: false`. The municipal Gestiona board itself is accessible and explicitly empty, not blocked. The archive returned HTTP 200 on all pages requested. Do not treat this discrepancy as evidence that the ten unreturned notices do not exist.

## Planning/projects feed

The Generalitat's official POUM register page <https://territori.gencat.cat/ca/06_territori_i_urbanisme/planejament_urbanistic/pla_dordenacio_urbanistica_municipal_poum/poum/> lists Tèrmens among POUMs published in 2022 and links the official RPUC record <https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/262235>. Projects remain enabled, with one deterministic record for the current municipal POUM. The RPUC is the planning source, separate from announcement capture. No project geometry or exact approval/publication day is asserted. The Generalitat's Mapa urbanístic de Catalunya provides additional official planning context: <https://territori.gencat.cat/ca/06_territori_i_urbanisme/observatori_territori/mapa_urbanistic_de_catalunya/>.

No verified public granted-licence register or municipal schedule source was found. Licences and schedule remain disabled; missing-coordinate jitter is disabled.
