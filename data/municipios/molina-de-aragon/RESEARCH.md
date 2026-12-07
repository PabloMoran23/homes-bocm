# Molina de Aragón: notice and planning sources

## Official notice capture

- Primary source: [Municipal electronic notice board](https://molina-aragon.sedelectronica.es/board), operated on the town's official Gestiona sede. The linked municipal portal is [Sede Electrónica - Inicio](https://molina-aragon.sedelectronica.es/info.0); its home page identifies the municipal website and the notice board. A municipal employment notice also identifies this URL as the digital notice board.
- The board is a Gestiona `AdvertisementBoardListPanel`; use the shared `municipio.gestiona_board` reader. It captures all subjects and retains source title, official document URL, publication date where shown, expediente, procedure, category, and description. No subject filter is used.
- Public source pages visited: `/board` (one page; one row exposed; no “Mostrar más”/pagination control), and `/info.0` (redirect loop during direct read; its existence/linkage was visible in the official search result). The municipal website root also redirected in a loop when fetched directly. No separate municipal board archive or dedicated official mirror was discovered. The Guadalajara provincial gazette is a useful independent official publication source, but it is a general BOP rather than a municipal board/archive and is outside this municipal capture.
- Live run: `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/`, on 2026-12-05. Result `status=ok`, 1 notice, 0 pagination clicks, `truncated=false`, state `complete=true`. Evidence is in `evidence/board-first-page.html`, `evidence/anuncios.jsonl`, and `evidence/anuncios_state.json`.
- Captured row: `COMUNICACINGENERAL20261030-2725`, expediente `1139/2026`, procedure `Disposiciones Normativas`, original category `Anuncios`, description “EDICTO sobre inscripción de finca con referencia catastral 3919003WL9231N0001YU”, documented publication date `2026-11-09`. No end date or attachments were exposed in the board row. The listed title is preserved as published, including its apparent spelling/encoding as rendered by the source.
- Pagination contract is tested using deterministic mocked pages. The live board exposed only one page and did not expose a public archive control, so historical notices no longer displayed by the board are not covered. The capture is complete for the currently exposed board listing; this does not assert historical archive coverage.

## Planning and other feeds

- The Government of Aragón's [SIUa planning viewer](https://idearagon.aragon.es/SIUa/visor) and [SIUa information page](https://www.aragon.es/urbanismo/siua) are useful official planning references and describe coverage of municipal plans. The viewer reports vector-layer updates in November 2025. In this task, no stable public municipality-specific record list or export route for Molina de Aragón was verified, so `proyectos.enabled` remains false rather than producing inferred or unsupported project rows. This can be revisited if a stable SIUa/API export is identified.
- No reliable public municipal licence register was identified. `licencias.enabled=false`; `schedule.enabled=false`; missing geocode jitter is disabled.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_molina_de_aragon` — 2 tests passed. Tests cover a non-urbanism notice and multiple-page reader behavior.
