# La Riera de Gaià — INE 43126

Research and live capture: 6 December 2026.

## Official notice board and coverage

The municipal website links **Tauler d'anuncis** to the official Gestiona board:

- Municipal access page: https://www.rieradegaia.cat/tramits/seu-electronica/
- Official board: https://ajuntamentlarieradegaia.eadministracio.cat/board/
- Official seat: https://ajuntamentlarieradegaia.eadministracio.cat/

The board lists all announcement types together and exposes a “Veure'n més” continuation. The shared `municipio.gestiona_board` reader followed that continuation with its session-bound Wicket request. The live `municipio.anuncios_runner.update` capture visited the board and one continuation page (1 click), returned 17 notices, and reported `truncated: false` / state `complete: true`. No separate archive page or archive control was exposed during this capture. The board and continuation were read in full; the reader's 60-click ceiling was not approached.

Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. Publication dates explicitly shown span **2026-02-04 through 2026-12-02**. Captured metadata includes globally stable Gestiona IDs derived from the source host and document UUID, source URL, title, expediente, procedure, original category, description, and publication date. All 17 rows are retained as pending classification. The board contains notices from several subjects; for example, the non-urbanism “ANUNCI” for *Padró fiscal cementiri 2026* is retained with procedure `Padró Fiscal`, category `Anuncis`, expediente `374/2026`, and publication date `2026-11-18`. This confirms the capture does not limit notices to planning.

Coverage is the public content currently exposed by the municipal Gestiona board. No additional municipal e-Tauler mirror was linked from the official municipal services page. The Diputació's general BOPT archive (https://dipta.cat/bopt) is a useful related publication source, but it is a general provincial gazette, not a dedicated municipal board or municipal issue archive, so it is outside this municipal capture. The independent Catalan public procurement profile is likewise not included in the notice-board feed.

## Planning output

The municipal Urbanisme page identifies its POUM as expediente **2007/026337/T**, approved **2008-07-09**, and published **2009-02-11** in DOGC 5316. It points readers to the Generalitat's Registre de planejament urbanístic de Catalunya (RPUC). The RPUC POUM document is available at:

- Municipal planning record: https://www.rieradegaia.cat/serveis/urbanisme/
- RPUC POUM document: https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=188508&downloadType=1&idioma=ca
- RPUC document search: https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/

The verified municipal planning record is emitted as one normal project row; the live adapter run returned one row. This is a current general-plan record, not a feed of every historical planning change or a claim that the source lists current development applications. No project geometry was verified, so coordinates are null. No public municipal licence register was verified; `licencias.enabled` remains false. `schedule.enabled` is false and `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_riera_de_gaia -v`: 3 tests pass. Tests cover POUM fields and missing-source rejection, plus a non-urbanism Gestiona notice and a second-page continuation.
- Live notice capture: 17 rows, 1 click, complete, not truncated.
- Live planning adapter: 1 POUM row with explicit approval/publication dates and no inferred coordinates.
