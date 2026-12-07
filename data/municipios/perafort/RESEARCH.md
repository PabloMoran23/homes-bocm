# Perafort — INE 43103

## Official sources checked

- Municipal electronic notice board: https://perafort.eadministracio.cat/board/ — HTTP 200 on 2026-12-06. The municipality's official eAdministration homepage links to its `Tauler d'anuncis`. The board is a Gestiona `AdvertisementBoardListPanel`; the shared reader parsed its complete currently exposed list. The board offered no “Mostrar más” control during this capture and no distinct public archive link or archive route was exposed. A direct probe of `https://perafort.eadministracio.cat/board/archived` returned HTTP 404. This is coverage of the public active board as exposed by the site; no archive was claimed where the site exposes none.
- Municipal landing page: https://perafort.eadministracio.cat/info.0 — identified by search as the official home and as linking to the notice board. Direct fetch redirected repeatedly during the probe; the board itself remained accessible.
- Official transparency notice-board description: https://seu-e.cat/ca/web/perafort/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis — describes the local board as containing municipal announcements and points readers to the new electronic municipal site.
- Planning index: https://seu-e.cat/ca/web/perafort/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic — links to the Generalitat RPUC and MUC. Planning norms page: https://seu-e.cat/ca/web/perafort/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/normativa-d-urbanisme — lists the 1998 subsidiary-plan map and norms, and links to RPUC/MUC. The official RPUC lookup is https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43103; automated access resolved to the Angular application shell rather than searchable records. Although RPUC/MUC are authoritative planning references, no reliable project-level feed was verified for this adapter, so `proyectos.enabled` is false with that limitation documented. No project or license rows are fabricated.
- BOPT (Diputació de Tarragona) is the general provincial gazette. It is useful for cross-checking municipal publications, but is not a dedicated Perafort board/archive and is outside this municipal capture. The independent public procurement profile is likewise outside scope.

## Live capture

Ran `municipio.anuncios_runner.update` with the Perafort manifest and `manifest._output_dir` set to the workspace `evidence/` directory on 2026-12-06. It returned `status=ok`, 9 rows, 0 pagination clicks, `truncated=false`; `evidence/anuncios_state.json` records `complete: true`. All 9 records are pending classification. No keyword, subject, category, or date filtering was applied. Each record retains the source URL/document preview URL, title, explicit publication date, expediente, original category, procedure, and description. The shared Gestiona reader did not expose separate attachment links in its board rows.

Published dates present in the capture: 2019-07-15, 2025-07-02, 2026-10-29, 2026-11-19, 2026-12-03, and 2026-12-05. All 9 rows had a date, expediente, procedure, category, and description; no end date was exposed. Captured subject mix includes general notices, asset sale/conditions, activity communications, budget modification, planning items, and an ordinance/data-protection item. These original source categories/procedures are preserved without interpreting or filtering them.

The full local evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The public board is currently reachable and non-empty. This is a complete read of the currently exposed active list, not a claim that the site provides a historical archive.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_perafort` passed 2 tests. Tests preserve a non-urbanism notice and exercise multiple-page traversal and deduplication through the shared reader's injected fetch interface.
