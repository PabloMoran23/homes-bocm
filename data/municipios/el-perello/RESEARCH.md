# El Perelló municipal sources

## Announcement capture

- **Official board:** [AOC e-TAULER for Ajuntament del Perelló](https://tauler.seu-e.cat/inici?idEns=4310420002), linked from the municipality's [electronic office](https://seu-e.cat/ca/web/elperello/seu-electronica) under “Tauler d'edictes”. The board is an AOC-hosted dedicated municipal mirror (entity ID `4310420002`).
- The public board is a single-page application. Its read-only API uses `POST https://tauler.seu-e.cat/api/edictes` with an empty search and no category filters. `state=0` includes active and historical notices; the board reports that the historical archive is available (`amagarHistoric=false`). Pages are zero-based, with `size=100` and explicit `totalPages`.
- The adapter follows every page until the API's final page, deduplicates by the stable source notice number, and reads each notice's detail and signed-evidence endpoints. It retains original classifications, text, publication and removal dates, expediente, source filename, document UUIDs and evidence/detail links. A failed page, detail or evidence request marks the union truncated.
- **Live local capture:** `municipio.anuncios_runner.update` wrote to `evidence/` on 2026-12-06. It visited 10 listing pages (9 continuations), found 919 notices, and wrote 919 records; `evidence/anuncios_state.json` reports `complete: true`. No list, detail or evidence page failed.
- Explicit metadata in that capture: publication date 919/919 (2017-02-27 through 2026-12-03); removal/end date 914/919; description 919/919; expediente 919/919; source filename 919/919; attachment document IDs 919/919. Original categories include `Publicació`, `Interna - Àrea de gestió`, `Recursos Humans`, `Recursos Econòmics`, `Ordenances i reglaments`, and `Urbanisme`. The capture includes employment and other non-urbanism matters without subject filtering.
- The municipal [transparency “Tauler d'edictes i anuncis” entry](https://seu-e.cat/ca/web/elperello/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) describes the same current-proceedings function and links out to AOC; it is not a second board. The municipal [e-office archive switch](https://tauler.seu-e.cat/inici?idEns=4310420002) exposes historic records through the same list API, so both current and archive notices are included.
- The [general Butlletí Oficial de la Província de Tarragona](https://www.dipta.cat/bopt/) is a separate provincial gazette and is not merged into this municipal-board capture. The e-TAULER includes any municipal notices also posted there. The [current contractor profile](https://contractaciopublica.gencat.cat/) and the historical [Diputació contractor profile](https://pdc.diputaciodetarragona.cat/) are procurement feeds, not dedicated municipal notice boards, so they are not captured here.

## Planning and other project output

- The municipality's [Urbanisme page](https://www.elperello.cat/urbanisme) links to the current planning regulations, POUM information, application models and static maps. It does not expose a reliable, enumerated feed of planning publications or current projects from which to build the normal project output. Therefore `proyectos.enabled: false`; no project records or dates have been inferred from static references.
- `licencias.enabled`, `schedule.enabled` and `geocode.jitter_missing` remain false. No coordinates are supplied.

## Validation

- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_perello` (2 tests passed).
- The tests exercise an employment notice, original category and date preservation, file/expediente metadata, attachment URL construction, and pagination across two pages.
