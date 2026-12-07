# Alfajarín: official publications and planning coverage

## Notice capture

- Official municipal notice board: <https://alfajarin.sedelectronica.es/board/>.
- Official sede homepage: <https://alfajarin.sedelectronica.es/info.0> (the root URL redirects here).
- The sede identifies itself as Alfajarín's electronic office and exposes the board in its main navigation. Its homepage shows the latest notices and a “Más publicaciones” link to the same board. The board page has a description search form, but no separate historical archive, dated archive index, category feeds, or further-page control was exposed during this review.
- Captured all rows available in the board's unfiltered listing with the shared `municipio.gestiona_board.read_board` reader. The live run visited the board listing once, made 0 “Mostrar más”/AJAX requests, returned 16 distinct notices, and reported `truncated: false` (`complete: true`). No subject, category, or date filter was applied.
- Local live capture: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` in the job workspace. The runner preserved Gestiona document IDs as stable IDs, absolute preview-document URLs, explicit publication dates, expediente, source category and procedure, and descriptions.
- Metadata observed: all 16 records have source category `Anuncios`, an explicit publication date (range `2026-03-13` through `2026-11-29`), expediente, procedure, description, and a public preview-document URL. Procedures include generic procedure, budget amendments, fiscal ordinance approval/amendment, normative provisions, and personnel selection. The capture leaves all records `clase: pendiente` for later classification. The board rows did not expose separate attachment URLs or end dates.
- Coverage boundary: this is a complete read of the current public board listing at capture time. The board did not expose a public historical archive, so this capture does not claim back-catalog coverage. A separate municipal physical notice board could not be verified online.

## Other official publication sources checked

- The sede homepage and the board were checked as the municipal publication surfaces. No additional municipal board or dedicated official mirror hosted by the Diputación was found.
- The Boletín Oficial de la Provincia de Zaragoza is a general provincial gazette, not a dedicated Alfajarín municipal board/archive, so it is outside this municipal capture. Useful source: <https://bop.dpz.es/>. Individual BOPZ notices are linked from some board records, but the general gazette is not added as a second feed.
- The Boletín Oficial de Aragón is likewise a general regional gazette, not a dedicated Alfajarín archive: <https://www.boa.aragon.es/>.
- The board's source rows themselves include local notices whose titles mention BOPZ issues, including budget, tax and normative matters; those municipal board copies are included.

## Planning and other datasets

- Consulted the official transparency page cited in Alfajarín's published notice: <https://alfajarin.sedelectronica.es/transparency/d57f1682-6240-4183-bb46-a8d85f2be7f8/>. It returned public documents/links but did not expose a complete, reliably enumerable planning or project inventory or a feed with stable project records. Therefore `proyectos.enabled: false`; no planning feed is asserted or inferred from unrelated documents.
- Licences are disabled because no public, reliable register of granted licences was verified. Schedule is disabled. Missing-coordinate jitter remains disabled.

## Configuration and validation

- Manifest identity: INE `50017`, province Zaragoza, autonomous community Aragón (`aragon`).
- The manifest sets `anuncios.enabled: true` and the official `anuncios.board_url`. This is a Gestiona site, so the shared reader performs capture and pagination; no custom announcements reader is needed.
- Deterministic parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alfajarin` — 2 tests passed, including a non-urbanism employment notice and two-page pagination behavior.
- Live local capture: `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory — `status: ok`, 16 rows, 0 pagination clicks, not truncated.
