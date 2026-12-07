# Albelda de Iregua — INE 26005

## Official notice sources

- [Official Gestiona e-sede notice board](https://albeldadeiregua.sedelectronica.es/board/) — live HTTP 200 on 2026-12-07. The shared `municipio.gestiona_board.read_board` reader parsed the current board (3 notices, one board page, no AJAX “Mostrar más” request). The board exposes current notices; no separate public archive link was found there.
- [Municipal “Bandos y Noticias” archive](https://www.albelda.org/index.php/ayuntamiento/bandos) — official municipal website, with RSS/Atom links and numbered pagination. The adapter followed all 69 list pages (`start=0` through `start=340`) and captured 345 unique article records. This is included as a dedicated municipal publication list and unioned with the formal e-sede board. Dates are taken from the explicit publication `<time>` values; cards without a date remain null.
- [Government of La Rioja Portal de los Ayuntamientos](https://www.larioja.org/larioja-client/cm/portal-ayuntamientos/tkContent?idContent=871446&locale=en) — municipal ordinance index and BOR references; it is not a dedicated notice board/archive. [General BOR search](https://web.larioja.org/bor-portada/buscar-bor) and the separate procurement service are useful municipal links but were not mixed into notice-board capture.

## Live capture and evidence

`python -m municipio.anuncios_runner.update` was run with `manifest._output_dir` set to this job’s `evidence/`. It returned `status=ok`, 348 rows, and `truncated=false`: 3 e-sede records plus 345 municipal website posts, all marked `clase: pendiente`. All 348 records have explicit publication dates, spanning 2025-10-12 through 2026-12-04. The e-sede rows retain their source category and procedure (the captured board rows show category “Anuncios”); the website cards retain the “Bandos y Noticias” category. Source URLs, titles, explicit dates, descriptions, expediente/procedure fields, and available attachment links are preserved where exposed; seven website cards link attachments. A non-urbanism example is an e-sede notice whose description is “LISTA DE ADMITIDOS ESCUELA INFANTIL PERÍODO EXTRAORDINARIO CURSO 2026-2027” (publication 2026-11-30).

Evidence is in `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/source_pages.json`, and 70 saved HTML responses in `evidence/source_pages/` (one Gestiona board page and 69 municipal archive pages). The archive was fully paginated and duplicate post URLs were collapsed to stable IDs. The only capture scope gap is that the Gestiona board itself exposes current notices only; no public historical board archive was located. No page failed or hit a cap during this capture.

## Planning, licensing, and schedule coverage

The official [La Rioja SIU](https://www.larioja.org/territorio/en/ordenacion-territorio-urbanismo/siu-sistema-informacion-urbanistica) describes a planning system with municipal plans, modifications, developments, geolocated files, and downloadable plans. Its Albelda page, [SIU municipal map](https://siu.larioja.org/mapa_municipio.php?cod_ine=005), returned HTTP 403 to the public read-only capture request. The municipal [transparency page](https://www.albelda.org/index.php/ayuntamiento/portal-de-transparencia) says it is under construction. No project rows are emitted because the authoritative municipal planning feed’s detail endpoint was not publicly readable in this run; `proyectos.enabled` is false pending accessible feed data. This does not affect the complete notice capture above.

There are public licence application forms, but no verified public register of granted licences; `licencias.enabled` is false. No verified schedule feed was found; `schedule.enabled` is false. No coordinates were inferred and `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_albelda_de_iregua` — 2 tests passed, including a non-urbanism notice and archive pagination/union behavior.
- Live `anuncios_runner.update` — 348 rows, `truncated=false`, evidence preserved locally as listed above.
