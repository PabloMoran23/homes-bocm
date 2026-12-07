# Vilobí del Penedès — INE 08304

## Official sources

- [Municipal notices and edicts](https://www.vilobi.cat/ajuntament/anuncis-edictes) — HTTP 200 on 2026-12-06. It identifies AOC e-Tauler as the official certified electronic notice service and links to the Vilobí board. The page also carries one named employment notice of its own, which is included in the union. Its page-level “Darrera actualització: 27.09.2024” is not attributed to that notice as a publication date.
- [AOC e-Tauler for Vilobí](https://tauler.seu.cat/v2/inici?idEns=830410007) — public, readable archive. The app forwards to `tauler.seu-e.cat` and uses its public API. The call with state `0` returns active and historic notices without category or date filters. There were 46 records on two pages in this capture.
- [Seu-e municipal notice mirror](https://seu-e.cat/ca/web/vilobidelpenedes/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) — HTTP 200 and points to the same e-Tauler entity, not a second board.
- [Municipal urban-planning transparency page](https://seu-e.cat/ca/web/vilobidelpenedes/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) — links to the Generalitat’s [RPUC municipal search](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=08304) and [MUC viewer](http://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08304&set-locale=ca). The RPUC confirms the current Text refós del POUM. The planning output retains the current POUM with its official RPUC document link; it does not claim a complete extract of every historic modification or project in the registry.
- The [RPUC document](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=266021&downloadType=1&idioma=ca) records definitive approval on 2013-11-06 and publication on 2014-01-24. Those dates are included as approval and publication dates, respectively.

## Capture coverage

Live local capture ran through `municipio.anuncios_runner.update` on 2026-12-06, with `manifest._output_dir` set to this directory’s sibling `evidence/`. It made 50 public GET/POST requests: the AOC landing page, two list pages, 46 individual notice detail pages, and the municipal notices page. The 46 e-Tauler rows comprised 2 tagged `ACTIU` and 44 tagged `HISTORIC`; the municipal page added one employment notice not represented by the board listing. The resulting union contains 47 notices and was complete (`truncated: false`).

The captured e-Tauler publication dates span 2023-03-28 through 2026-11-04. Explicit withdrawal dates are retained when present. Source titles, descriptions, status tags, original AOC classification fields and stable document IDs are preserved. The API does not provide separate expediente or procedure fields for these rows, so those fields remain empty. AOC document UUIDs are retained through public document-info links. The additional municipal employment notice has no documented publication date in its notice block, so its date is empty.

There was no access denial or failed page in the live capture. The e-Tauler API and its exposed archive were readable anonymously. General BOPB searches and a separate procurement service are not included: they are not dedicated municipal notice-board mirrors. The municipal page’s old employment item is included because it is directly displayed on the municipal notices page, irrespective of its date.

## Other coverage

- `proyectos.enabled` remains true and outputs the verified current POUM record separately from notice capture. No project geometry was verified; `publication_ready` is false and no coordinates are supplied.
- `licencias.enabled` and `schedule.enabled` are false. No public awarded-licences register was verified, and there is no scheduling feed configured.
- `geocode.jitter_missing` is false.

## Validation and evidence

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vilobi_del_penedes` — 5 tests passed. Tests cover a non-urbanism employment notice, two-page pagination, explicit dates, original category preservation, expediente extraction, and an undated municipal-page notice.
- Live `anuncios_runner.update`: `status=ok`, 47 rows, 1 additional list page, `truncated=false`; all 47 rows were marked `pendiente` by the shared capture pipeline.
- `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and `evidence/proyectos.jsonl` preserve the local capture output. No external writes, deployment, database, or GitHub operations were performed.
