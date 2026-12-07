# Estella-Lizarra municipal sources

Research and live capture: 2026-12-07.

## Notices

The official notice board is the Sedipualba site linked from the municipality's [electronic seat](https://sedeelectronica.estella-lizarra.com/default.aspx): [published notices](https://sedeelectronica.estella-lizarra.com/tablondeanuncios/default.aspx), [previously published notices](https://sedeelectronica.estella-lizarra.com/tablondeanuncios/default.aspx?pub=false), and its [RSS feed](https://sedeelectronica.estella-lizarra.com/tablondeanuncios/tablon_rss.aspx). The published list contains every area (municipal resolutions, notices, public employment, subsidies and aid, other administrations, and others); no category or date filters are used. The board rows expose title, date, and detail URL. Detail pages expose the announcement code, exposure dates, timestamp, description, and document links. The source does not expose a per-item area/category or procedure in its public list/detail pages, so those fields are left out.

The municipality's [historic tablón](https://www.estella-lizarra.com/actualidad/tablon/) says official notices have been published on the electronic seat since July 2020. The remaining page links older municipal notices and documents; these are captured as a second official archive. The municipality's [urbanism page](https://www.estella-lizarra.com/servicios/urbanismo/) is a dedicated planning/document inventory, used for the separate projects output. BON links embedded in municipal notices are retained as notice attachments/source links; the general [Boletín Oficial de Navarra](https://bon.navarra.es/) is not crawled as an unrelated province-wide feed. The municipality also links a [procurement and contracts page](https://www.estella-lizarra.com/actualidad/contratacion/), which is a separate service rather than its notice board and is outside this capture.

### Capture evidence

Live `municipio.anuncios_runner.update` ran with `manifest._output_dir` set to `evidence/`. It visited both one-page board lists (16 published and 30 previously published rows), the one-page RSS feed (16 items), the one-page municipal historical tablón, and the linked Sedipualba notice detail pages. The union deduplicated to 96 records: 46 electronic-board records and 50 historical-tablón records. Each record has a stable municipality/source/document ID and an absolute HTTP(S) source URL. The board detail data contains an announcement code, description, and attachment links for 48 records; 48 records have an explicit publication date (range `2023-12-11` to `2026-12-02`), and 32 have an explicit end date (range `2024-07-19` to `2026-12-03`). Dates are omitted where not documented. Captured notice rows are marked `pendiente` for later classification.

The board and RSS returned overlapping records and were deduplicated by announcement ID. No pagination links appeared on either board list during this capture. No page failed or hit a cap/loop; the runner state records `complete: true`, `rows: 96`. No general BON issue archive was included because it is not a dedicated municipal mirror. Procurement feeds are likewise outside scope.

## Planning output

The municipality maintains the dedicated urbanism inventory above with named reparcelation/urbanism items and directly linked documents. It yielded four project records in `evidence/proyectos.jsonl`; available documents are attached, but the page does not provide verified project geometry or publication dates for these inventory entries. The manifest enables projects and leaves geometry unavailable. Licences and schedule remain disabled; missing-coordinate jitter is disabled.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_estella_lizarra` passes four deterministic tests, including non-urbanism employment notices, following an exposed next page, date/attachment parsing, and project-document grouping.
