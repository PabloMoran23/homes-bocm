# Tivissa: research and capture

## Official sources

- Municipal electronic notice board: https://tivissa.eadministracio.cat/board/ (esPublico Gestiona, linked from https://tivissa.eadministracio.cat/ and the municipal site). The shared `municipio.gestiona_board.read_board` reader is used.
- Municipal website notice-board landing page: https://www.tivissa.cat/ajuntament/informacio/tauler-danuncis/ . It currently contains its heading and municipal navigation but no separate notice list or archive entries; it links to the electronic board as the authoritative live board.
- Municipal planning inventory: https://www.tivissa.cat/ajuntament/informacio/poum/ . It lists the Normes Subsidiàries and named modifications/special plans, with links to the Generalitat RPUC. This is a useful planning feed and is separate from announcement capture.
- Urbanism landing page: https://www.tivissa.cat/ajuntament/informacio/urbanisme/ .
- The general BOPT and the Catalan procurement profile are separate services, not dedicated mirrors of Tivissa's notice board, so are not included in the municipal board capture.

## Live capture

Captured with the required local environment using `municipio.anuncios_runner.update`; `manifest._output_dir` pointed at `evidence/`.

- Board pages visited: 1 (`/board/`); the page exposed no “Mostrar más”/next-page control, so there were 0 pagination clicks. No public archive control was exposed on the board. The municipal website's “Tauler d'Anuncis” page did not expose a second list/archive.
- Result: 2 notices, `truncated=false`, `complete=true`; both were pending classification. Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Notice dated 2026-11-05: “Anuncio del Extracto de la Convocatoria en el BOP”; expediente 1249/2026; procedure “Concessió de Subvencions”; original category “Anuncis”; description identifies the “Vals Pluja de regals” Christmas fair aid call; official document link https://tivissa.eadministracio.cat/preview-document/a72ea6de-d39f-4cf9-b511-a9f2ea302d61.
- Notice dated 2025-03-28: “Exp 25-24 LLISTAT Aj. Tivissa”; expediente 1473/2024; procedure “Procediment Genèric”; original category “Anuncis”; description “Llistat Jurat Popular 2025/2026”; official document link https://tivissa.eadministracio.cat/preview-document/d1e1c3d7-6630-4a95-9c45-ced0c5f2fe9c.
- No gaps were observed in the currently exposed active board. The board does not expose a historic archive, so this capture does not claim historical notices beyond what the official board publishes.

## Planning and other coverage

The municipal POUM page exposes the planning inventory with RPUC links (including the original Normes Subsidiàries and subsequent modifications and special plans). The inventory contains dates printed in its table, but it does not provide a uniform live register, geometries, or project status; the project capture remains distinct from this notice-board snapshot. Licences and schedule are disabled. Missing geocodes are not jittered.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_tivissa` passes. Tests cover a non-urbanism notice, date/category retention, and reading a second page.
