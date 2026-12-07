# Salas de los Infantes (INE 09330)

Research and live capture performed 2026-12-06 using public, read-only HTTP access.

## Municipal notices

- Official notice board: <https://salasdelosinfantes.sedelectronica.es/board/>. The municipality's official website links to this Gestiona sede at <https://www.salasdelosinfantes.net> (transparency page and electronic-services link). The shared `municipio.gestiona_board.read_board` reader followed its Wicket “Mostrar más” request and read both pages: 19 notices total, 1 AJAX click, `truncated=false` / state `complete=true`.
- Live output is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. It contains 19 globally stable Gestiona IDs and source preview-document URLs. The source provides title, category, procedure, expediente, description and publication date for these records. All 19 have an explicit publication date from 2026-01-29 through 2026-12-04; no end dates were present in the extracted board fields. Source categories: 16 `Empleo Público`, 3 `Anuncios`. The capture includes employment and non-employment notices (including fiscal-padron notices and a delegation announcement); no topic filtering is applied.
- The board's public view exposes current notices and paginates them with “Mostrar más”; no separate public historical-board/archive link was exposed on the board page. The municipal website's official mirror is the sede home page, which presents the same board feed.
- A separate host, <https://ayto-salas.sedelectronica.es/board/>, was reachable but is not linked by the municipality's own website, identifies itself only as “Salas,” and is not verifiably the Salas de los Infantes authority. It was not included to avoid mixing another authority's records. No separate municipal gazette was found. Notices appearing in the general BOP are captured when placed on the municipal board; the general provincial gazette and procurement profile are separate feeds outside this municipal capture.

## Urban-planning project feed

- Official municipal archive: <https://www.salasdelosinfantes.net/ayuntamiento/reglamentos-y-ordenanzas>. Its “Normas de contenido urbanístico” section links urban-planning instruments and documents. The adapter followed all six archive pages (`?page=1` through `?page=5` as well as the first page) and captured 14 planning-document links. Live output is preserved in `evidence/proyectos.jsonl`.
- The archive provides document titles and absolute PDF links, but does not publish explicit record-level dates alongside these links. Dates are left unset; filename numerals are not treated as publication dates. The documents do not provide verified project coordinates or geometry, so `publication_ready` is false and no coordinates are emitted.
- The Junta de Castilla y León [Archivo de Planeamiento Urbanístico (PLAU)](https://servicios.jcyl.es/PlanPublica/default_plau.do) is a useful official regional search resource. The municipal capture uses the directly exposed municipal archive, not inferred dates or geometry from a secondary source.

## Other coverage settings

- `licencias.enabled=false`: no reliable public register of granted licences was verified.
- `schedule.enabled=false`: no verified municipal publication schedule feed was found.
- `geocode.jitter_missing=false`.
- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_salas_de_los_infantes` passes 3 tests, covering a non-urbanism notice, shared-reader pagination, and official archive pagination/link parsing.
