# Santa Eulàlia de Riuprimer: official notices

## Sources and scope

- Municipal e-Transparency identifies the official **Tauler d'edictes i anuncis** under Acció de govern i normativa: <https://seu-e.cat/ca/web/santaeulaliaderiuprimer/govern-obert-i-transparencia/accio-de-govern-i-normativa>.
- The dedicated official mirror is the AOC e-TAULER for entity `824760009`: <https://tauler.seu-e.cat/inici?idEns=824760009>. It is hosted by the Consorci Administració Oberta de Catalunya and contains both current and historical municipal notices.
- Public list API: <https://tauler.seu-e.cat/api/edictes>. The adapter uses the municipality-specific `ens=824760009` and all-status query. Notice detail and documents are obtained from the same e-TAULER service.
- The municipal website's e-Office information page points to the same e-Office/e-TAULER service: <https://www.santaeulaliariuprimer.cat/ajuntament/que-es-la-seu-electronica>.

The municipal AOC board and its dedicated archive are the notice sources captured here. The general BOP de Barcelona and the separate public procurement profile are not municipal-board mirrors, so they are not included. The municipal transparency page lists other transparency resources, but does not expose a second notice listing independent of e-TAULER.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.

- Board: <https://tauler.seu-e.cat/inici?idEns=824760009>
- List feed: <https://tauler.seu-e.cat/api/edictes?ens=824760009&locale=ca>
- Pagination: 39 pages visited, zero-indexed pages 0–38, 10 entries per page except the last (6). The API reports 386 notices and 39 pages. Starting at page 0 is required; page 1 omits the first 10 entries despite the API's page count.
- Captured: **386 notices**, including the publicly listed current notices and historical archive. Each record's detail response was read successfully; 386 of 386 entries have stable e-TAULER detail links, descriptions, original classification metadata, and a document resolver link. The e-TAULER reports source publication dates for all 386 and withdrawal dates for 381. Dates are normalized from the source to ISO format.
- Publication-date range: `2018-12-07` to `2026-12-03`. Documented withdrawal-date range: `2019-01-01` to `2027-01-15`.
- Source metadata: classifications were retained as published. 367 details provide “Tipus de documents”; 119 “Procedència”; 58 “Matèries”; and 4 “ETAULER” classifications (some notices have multiple classifications). The source does not expose a separate procedure field in the captured detail schema. Every notice has one or more official document resolver links.
- Capture state: `complete: true`, `truncated: false`; no failed pages or detail records. A non-urbanism item in the live capture is “Aprovació de la taxa i el padró de desembre de l'escola bressol”.

Raw source responses and output files are preserved in `evidence/`: `etauler_pages.json`, `etauler_details.jsonl`, `etauler_capture_meta.json`, `anuncios.jsonl`, and `anuncios_state.json`.

## Planning and other feeds

No reliable, structured municipal planning feed was verified, so `proyectos.enabled` is false. Official planning-related notices published on the board are included in the all-subject announcement capture. No public register of granted licences was verified (`licencias.enabled: false`). No municipal event schedule was configured (`schedule.enabled: false`).

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santa_eulalia_de_riuprimer` passes. Tests cover a non-urbanism notice, multi-page pagination, and a failed page producing `truncated: true`.
