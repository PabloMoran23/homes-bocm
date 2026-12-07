# Irurtzun: official notice capture research

## Sources verified

- [Sedipualba electronic notice board](https://sedeelectronica.irurtzun.eus/tablondeanuncios/default.aspx): active municipal notices, with public detail pages and attachment downloads.
- [Sedipualba withdrawn notice archive](https://sedeelectronica.irurtzun.eus/tablondeanuncios/default.aspx?pub=false): the page identifies itself as the historic archive and offers year and original-area filters. It reports five pages without filters.
- [Sedipualba notice RSS](https://sedeelectronica.irurtzun.eus/tablondeanuncios/tablon_rss.aspx): 14 entries, matching the active board listing.
- [Ayuntamiento's Animsa official notice archive](https://irurtzun.animsa.es/anuncios/): a dedicated municipal mirror with five Spanish archive pages and individual notice pages.
- [Animsa notice RSS](https://irurtzun.animsa.es/anuncios/feed/): 10 recent entries, a subset of the archive.

The municipal homepage links to its electronic seat. The seat also links to the [Portal de Contratación de Navarra](https://portalcontratacion.navarra.es/) and the [Boletín Oficial de Navarra](https://bon.navarra.es/). Those are separate procurement and general gazette services, so they are not part of this municipal-board capture. Notices about procurement or planning that appear on either municipal board are retained without filtering.

## Capture performed

The live capture ran through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-06. It returned 167 notices, all marked pending classification by the shared runner:

| Source | Notice records | Pages and metadata |
| --- | ---: | --- |
| Sedipualba board and archive | 146 | 14 active notices plus withdrawn notices across all 16 offered years (2011–2026) and all 8 listed areas. The 146 detail pages supplied titles, publication and end dates, descriptions, and attachment links. The archive area was preserved as `categoria`; the active list itself does not show a category for 14 entries. |
| Animsa municipal mirror | 22 | All 5 Spanish archive pages and all 22 detail pages. The pages provide titles, dates, original categories, descriptions, and attachment links. One exact cross-source copy of “Presupuesto 2024” was deduplicated; both official source URLs and each source's publication date remain in the row metadata. |
| RSS verification | 0 additional | Fetched both feeds; all entries were already represented in their respective HTML board or archive. |

Overall, all 167 deduplicated rows have an explicit publication date and description. Sedipualba has an explicit exposure end date on all 146 rows; the Animsa pages do not document an end date. The capture retained 595 attachment links. Dates were normalized to ISO `YYYY-MM-DD`; no missing date was inferred.

The capture visited 305 public pages/responses: 1 active board, 1 archive index, 128 year/area archive searches, 146 Sedipualba notice details, 5 Animsa archive pages, 22 Animsa notice details, and 2 RSS feeds. The archived Sedipualba listing initially reports five pages. Public year and area filters were used to enumerate all categories and years without filtering notices out. One combination, 2026 / “Convocatorias y concursos,” reports two pages. Its public page selector returned page 1 again when followed, so at least one notice on the remaining page could not be captured. The adapter returns `truncated=true` for this gap; `anuncios_state.json` therefore records `complete: false`. This is the only observed partial-coverage gap. The source pages and raw responses used in this capture are preserved in `evidence/`.

## Other municipal data feeds

The official sources verified here expose notices, including planning notices, but no reliable dedicated planning feed with a project inventory and geometry was found. Accordingly `proyectos.enabled` is false; planning-related notices remain included in the announcement capture. Licences and schedule are disabled, and missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_irurtzun` passes. Tests cover a non-urbanism municipal bando, source dates and attachment parsing, and pagination across multiple Animsa archive pages.
