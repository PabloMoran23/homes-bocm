# Abadín: official notices and municipal feeds

## Notice sources reviewed

- Official municipal electronic seat: <https://abadin.sedelectronica.gal/info.0>.
- Dedicated official notice board: <https://abadin.sedelectronica.gal/board/>. The seat identifies its platform as Gestiona and links to this board. It is the municipal publication source configured in the manifest; the shared `municipio.gestiona_board` reader follows its “Mostrar más” pagination, keeps the source's category and procedure, and assigns stable IDs from the seat host and document UUID.
- Official Diputación de Lugo provincial gazette: <https://www.deputacionlugo.gal/es/boletin-oficial-da-provincia-de-lugo/ultimo-bop?page=0>. This is a general BOP archive, not an Abadín-specific municipal board, so it is outside this capture. BOP notices that point readers to the municipal seat do not replace the board's own records.
- No separate Abadín-specific municipal board mirror or public notice archive was exposed by the official seat page reviewed. The home page's latest-notice teasers resolve to documents also listed on `/board/`; the dedicated board is the authoritative list used for capture.

## Live capture

Executed `municipio.anuncios_runner.update` with the manifest's `_output_dir` set to the workspace `evidence/` directory, using the read-only public board URL above.

- Result: `status=ok`, 4 notices, 0 “Mostrar más” requests, `truncated=false`, `complete=true`.
- Pages visited: official seat home at `/info.0` to confirm the board link, then the dedicated `/board/` listing. The complete board fit on its first page; no archive or subsequent page link was exposed.
- Captured evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Fields available on the live rows: stable ID, source seat, UUID, absolute preview URL, title, expediente, original procedure and category, description, and publication date. All four source categories are “Anuncios”. The board did not expose a closing date or separate attachment URLs in its row listing; each row's official preview-document URL is retained.
- Publication dates explicitly shown: 2026-11-09, 2026-11-04, 2025-11-27, and 2025-01-01. These are source dates, not inferred dates.
- Captured notices include the voter list (expediente 60/2026, `Procedemento Xenérico`), public information on a battery energy storage facility (679/2026, `Acceso á Información Pública`), biomass management on the Mondoñedo–Villalba I line (644/2025, same procedure), and the definitive 2025–2026 jury candidate list (511/2024, `Procedemento Xenérico`). No subject filters were applied.

## Planning, licences and schedule

The verified municipal seat provides a general notice board but no distinct, reliable planning feed or public planning inventory was found. The general BOP archive is not used as a planning feed. `proyectos.enabled` is therefore false. `licencias.enabled` and `schedule.enabled` are false, and missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_abadin` passes (3 tests), covering a non-urbanism notice with original metadata and multi-page reader behavior with deduplication.
