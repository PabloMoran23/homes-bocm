# Cofrentes — research and capture coverage

## Official notice board

- Municipal electronic seat: https://cofrentes.sedelectronica.es/info.0
- Official Gestiona public notice board (configured source): https://cofrentes.sedelectronica.es/board/
- The board is a dedicated municipal board, so it is in scope. The independent provincial gazette and procurement service are not capture sources here.
- The seat landing page presents a “Sede Electrónica Antigua / Publicaciones” link, but the live landing page currently redirects in a loop when fetched directly and did not reveal a usable archive URL. The available live Gestiona board was successfully read. Its page has no pagination control today; the shared reader is configured to follow all exposed “Mostrar más” pages if present on later reads.

## Live capture

Capture was run through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.

- Board pages visited: 1 initial page; no continuation pages were exposed.
- Notices captured: 1; result complete, not truncated.
- Example notice: “INSTANCIA JUEZ DE PAZ”, category “Órganos de gobierno”, procedure “Administración Electrónica”, expediente `26/2026`, publication date `2026-08-18`; description is preserved from the board. No explicit end date was exposed.
- Evidence files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- A separate non-urbanism notice is used in parser tests, and pagination is tested with a deterministic two-page fixture.

## Other sources and planning

- Official municipal website: https://www.cofrentes.es/
- The website has published individual planning documents, including a municipal plan for protection of the castle, and the Generalitat's planning register is an official discovery point. No continuously updated, machine-readable municipal project feed was verified, so `proyectos.enabled` is false. This limits project capture; it does not affect the notice board.
- No reliable public licence register was verified: `licencias.enabled` is false. Schedule capture is disabled.
- The provincial BOP contains municipal legal notices, but is a general provincial gazette, not a dedicated Cofrentes issue archive/board; it is outside this municipal capture scope. The procurement platform is likewise separate.
