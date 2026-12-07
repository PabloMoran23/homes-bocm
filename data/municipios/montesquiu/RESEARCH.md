# Montesquiu — INE 08131

## Official sources checked

- https://www.montesquiu.cat/govern-obert/portaldetransparencia/anuncis-edictes?lang=ca — official municipal transparency page, HTTP 200. It identifies the electronic notice board and links to the municipal seat.
- https://montesquiu.eadministracio.cat/board/ — municipal electronic notice board, HTTP 200. This is a Gestiona board and the configured capture source. The public listing has no separate archive or page selector exposed in the response checked; no archive URL was offered from the board page.
- https://seu-e.cat/ca/web/montesquiu/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis — official Diputació/Localret transparency mirror route, HTTP 200. Its response is a transparency information page, not another enumerated notices feed, so it was not treated as an independent list.
- https://www.montesquiu.cat/govern-obert/portaldetransparencia — municipal transparency index says it includes municipal notice-board information and links the dedicated notice-board page above.
- https://seu-e.cat/ca/web/montesquiu/govern-obert-i-transparencia — official transparency index; its “Tauler d'edictes” route resolves to the same municipal notice-board service.

The BOP de Barcelona is a general provincial gazette and is outside this municipal-board capture. The municipal board page provides no link to a Montesquiu-only BOP issue archive. The municipal transparency and planning pages checked were descriptive indexes rather than a reliable public register/feed of planning cases; therefore `proyectos.enabled` is false. No granted-licence register was verified. Licences and schedules remain disabled, and missing geocodes are not jittered.

## Live capture

On 2026-12-06, `municipio.anuncios_runner.update` was run with the loaded Montesquiu manifest and `manifest._output_dir` set to the workspace `evidence/` directory. The shared Gestiona reader visited the board URL above (one initial page request, zero “Mostrar más” clicks), extracted 4 notices, and returned `truncated=false`; the resulting state records `complete=true`. Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The rows contain stable Gestiona IDs based on the board host and official document UUID, absolute preview-document URLs, titles, expediente, procedure, original category, description, and explicit publication dates. Four publication dates were available: 2026-12-03, 2026-12-02, 2026-12-02, and 2026-11-24. No end dates or attachment links are displayed as separate fields in the listing. New rows remain `clase: pendiente` for later classification. The current public board page has no page-more control and no explicit historical/archive control; accordingly this capture covers all notices exposed on the public listing checked, but does not claim an unlinked historical archive.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montesquiu`: 2 tests passed. Tests cover a non-urbanism procurement notice, source category/procedure and explicit date parsing, stable distinct document IDs, and a multi-page reader result.
- Live `anuncios_runner.update`: `status=ok`, 4 rows, 0 clicks, `truncated=false`.
