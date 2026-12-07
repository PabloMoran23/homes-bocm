# Fuentealbilla: capture research

## Official notice sources

- **Complete municipal archive:** [https://fuentealbilla.sedipualba.es/tablondeanuncios/default.aspx?pub=false](https://fuentealbilla.sedipualba.es/tablondeanuncios/default.aspx?pub=false). Linked from the municipality's own [Tablón de Anuncios](https://fuentealbilla.es/) and the [Sedipualba municipal homepage](https://fuentealbilla.sedipualba.es/default.aspx). The archive exposes eight numbered pages and individual public announcement records at `/tablondeanuncios/anuncio.aspx?id=…`; page selection is an ASP.NET form post, not a query-string page number.
- **Official RSS:** [https://fuentealbilla.sedipualba.es/tablondeanuncios/tablon_rss.aspx](https://fuentealbilla.sedipualba.es/tablondeanuncios/tablon_rss.aspx). At capture it returned one item, also present in the archive, so it adds no unique rows. It is not a substitute for the archive.
- **Other public municipal web pages:** [https://fuentealbilla.es/](https://fuentealbilla.es/) links the board and highlights a small number of municipal posts. These are not a separate paginated notice board; the authoritative notice capture is the full Sedipualba archive. The municipal profile-of-contractor link goes to the independent State Procurement Platform and is outside this municipal-board capture.

The Diputación's general BOP is a separate provincial gazette, not a dedicated Fuentealbilla mirror, so it is not included. No second dedicated municipal archive/mirror was found.

## Capture and coverage

Live capture ran through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. Result: **223 unique announcements**, **7 page transitions**, `truncated=false` / state `complete=true`. The reader visited all **8/8 archive pages** and fetched the public detail page for each listed record. All rows remain pending classification. The capture did not filter by subject or category; it includes employment, ordinances, tenders, election notices, public consultations and other announcements.

The board explicitly documents an exposure period for each row; these dates are recorded as `fecha_inicio_exposicion` and `fecha_fin_exposicion`, not treated as publication dates. The available start-date span is **2017-08-17 through 2026-11-27**. All 223 detail pages expose a publication seal timestamp; its date is recorded as `fecha_publicacion` and its full documented local timestamp as `fecha_hora_sello`. No expediente, original category, or named procedure fields were displayed on the public detail pages. Thirty detail pages contained non-empty description text; 222 exposed downloadable announcement or publication-order attachments (429 links total). Those source labels are preserved without assigning editorial categories.

Evidence saved in `evidence/`: eight raw archive pages, 223 raw public detail pages, plus `anuncios.jsonl` and `anuncios_state.json`. The feed was readable and returned records; no partial coverage was observed during this run. The RSS item overlapped with the archive.

## Planning and other feeds

No reliable public municipal planning feed or current, enumerated planning inventory was verified. The website has a general [Normativa Municipal](https://fuentealbilla.es/normativa-municipal/) section, but it does not expose a dependable feed of planning instruments or planning proceedings. Therefore `proyectos.enabled=false`. `licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false` are set as required. The procurement profile is useful as a separate feed but is not part of the municipal notice-board capture.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fuentealbilla` passed (2 tests), covering a non-planning ordinance notice and multi-page archive traversal.
