# Sacedón — INE 19245

## Official notice sources

- Municipal website notice archive: https://sacedon.es/tablon-de-anuncios/ — HTTP 200 on 2026-12-06. It is the municipal site's dedicated “Tablón de anuncios” and offers numbered historical archive pages. All 14 pages exposed during the capture were visited. Individual notice links resolve under https://sacedon.es/tablon/ and document downloads under https://sacedon.es/descargas/tablon/.
- Official electronic-seat board: https://sacedon.sedelectronica.es/board/ — HTTP 200 on 2026-12-06. This is the municipality's Gestiona active board and was read using the shared `municipio.gestiona_board.read_board` reader. The first page exposed 9 rows and no “Mostrar más” continuation, so 1 board page was visited.
- The homepage https://sacedon.es/ links to the electronic seat's official board. The seat identifies itself as “Sede Electrónica de Sacedón” and exposes the municipal announcement board. The website archive keeps historic notices after they are no longer exposed on the active board.

The capture merges both official municipal sources and removes duplicate records by title and explicit publication date. It does not ingest the general Boletín Oficial de la Provincia de Guadalajara, the independent procurement profile, or Bando Móvil public-interest notices; none is a dedicated municipal notice-board archive in scope. The BOP and procurement profile remain useful separate official links, but are not gaps in this municipal-board capture.

## Captured coverage and metadata

Live capture on 2026-12-06 through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to the supplied evidence directory, returned `status: ok`, 270 unique notices, and `truncated: false` (`complete: true` in `anuncios_state.json`). The archive contributed 261 records across 14 visited pages; the live Gestiona board contributed 9 records on 1 page. No page failures, loops, caps, or access denials occurred.

All 270 records carry an explicitly published date, from 2016-02-25 through 2026-12-02. The municipal archive provides title, original publication date, individual notice URL, and direct attachment links where listed; 252 captures have one or more attachment links. It does not expose a separate category, expediente, procedure, or description field in its archive listing. The Gestiona entries expose title, publication date, expediente, procedure, original category, description, and official document-preview URL. No dates are inferred from capture time, filenames, or document content. New records remain `clase: pendiente` for the shared classification pipeline.

The result is saved as `evidence/anuncios.jsonl` with `evidence/anuncios_state.json`; source links, notice metadata, original categories/procedures from Gestiona, and attachment links are retained in the records.

## Planning, licences and schedule

The official site and seat expose individual notices, including notices that may concern planning, but no reliable, separately maintained municipal planning feed or geospatial project register was verified. `proyectos.enabled` is therefore false; planning-related notices are still included in the all-subject announcement capture. No granted-licence register was verified, so `licencias.enabled` is false. `schedule.enabled` is false and `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sacedon` — 2 tests passed. Tests cover a non-urbanism notice, ISO publication date and absolute attachment URL, plus traversal of a two-page archive.
- Live `anuncios_runner.update` with evidence output directory — 270 notices, 14 archive pages plus 1 Gestiona board page, `truncated: false`.
