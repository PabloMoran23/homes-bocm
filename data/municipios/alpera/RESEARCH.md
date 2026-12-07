# Alpera municipal sources

Capture checked: 2026-12-06. Read-only public requests only.

## Notice sources

- Official current board: https://alpera.sedipualba.es/tablondeanuncios/default.aspx
- Official publication archive, linked as “Obtener certificados de publicación”: https://alpera.sedipualba.es/tablondeanuncios/default.aspx?pub=false
- Official RSS link from the board: https://alpera.sedipualba.es/tablondeanuncios/tablon_rss.aspx
- The town website links to that same Sedipualba board as its “Tablón de Anuncios”: https://alpera.es/
- The separate municipal “Bandos” page says “En Construcción”: https://alpera.es/bandos/

The custom adapter merges the current board, archive and RSS by Sedipualba notice ID, then reads each notice detail page for published attachments. It does not filter by topic. The capture visited the current list (13 rows), archive page 1 (30 rows), the RSS (13 items), and all 43 unique detail pages. Lists overlap; the deduplicated local capture contains 43 notices. It found 43 explicit publication dates from list/RSS metadata, 34 explicit end dates, and 89 attachment links from detail pages. The publication-date range is 2019-03-27 through 2026-12-03. The list supplies titles and displayed exposure dates; detail pages provide document links. Category, procedure, and expediente were not exposed in the public detail pages inspected, so they are not populated. No dates are inferred.

**Partial archive coverage:** the public archive page advertises 20 pages (30 rows per page). Its page selector is an ASP.NET postback. An anonymous read-only postback selecting page 2 returned the same page-1 notice IDs, so the adapter stops on the repeated page, marks `truncated=true`, and retains the available records. Pages 2–20 were not captured; the rest of the archive and any older notices beyond the displayed page remain a coverage gap. The RSS has 13 items and overlaps the currently exposed notices; it does not fill that archive gap. The local run wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` with `complete: false`.

## Other municipal coverage

- The municipal website has an “Ordenanzas y reglamentos” section, but no verified, regularly updated inventory of planning instruments or planning files was found. An occasional planning notice on the board is captured as an announcement; it is not evidence of a complete planning feed. `proyectos.enabled` is therefore false.
- The municipal home page links a Perfil del Contratante. Independent procurement services and the general Boletín Oficial de la Provincia de Albacete are outside the municipal board scope. No unrelated provincial or procurement feed is included, and their absence does not count as a board gap.
- Licences and schedule are disabled. Missing-coordinate jitter is disabled.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alpera` passes 2 deterministic tests, including a non-urbanism employment notice and two-page pagination. The live `municipio.anuncios_runner.update` returned `status: ok`, 43 pending notices, and `truncated: true` because the official archive postback repeated page 1.
