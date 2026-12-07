# Balazote: official publication sources

## Sources and scope

- **Electronic notice board:** [Tablón de anuncios de la Sede Electrónica de Balazote](https://balazote.sedipualba.es/tablondeanuncios/default.aspx). The list exposes a Web Forms page selector, active notice detail pages, publication and display-end dates, and attachments. The adapter POSTs each selector value with the public page state; `?page=N` is not used. At this capture, the board exposed 2 list pages and 36 notices. All 36 detail pages loaded successfully.
- **Official RSS:** [Suscripción RSS del tablón](https://balazote.sedipualba.es/tablondeanuncios/tablon_rss.aspx). It exposes the latest 20 records and is unioned by notice ID with the paginated list. It is not treated as a full archive.
- **Municipal website announcement archive:** [Anuncios](https://balazote.es/anuncios/). The separate municipal page exposes 10 accordion entries from its legacy announcements archive. These are included in the union, with the page URL and panel text retained. The page itself gives no explicit publication or display-end dates for these entries; dates mentioned in descriptions are not recast as publication dates.
- **Planning inventory:** [Plan de Ordenación Municipal](https://balazote.es/plan-de-ordenacion-municipal/). This dedicated official page links three POM documents hosted on the Diputación’s static host. The adapter writes these to normal `proyectos` output, separate from notices. The page is a document inventory, not a geospatial feed; no dates or coordinates are inferred and `publication_ready` remains false.

The town website also links a [Perfil del Contratante](https://contrataciondelestado.es/) and Balazote appears in the [Boletín Oficial de la Provincia de Albacete](https://www.dipualba.es/bop/). The procurement platform is a separate service, and the BOP is a general provincial gazette rather than a dedicated Balazote issue archive, so neither is part of this municipal capture. The municipal home page and social/event news are not used as substitutes for official notice lists.

## Live capture evidence

Capture run through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.

- Status: `ok`; 46 deduplicated output records; `truncated: false`; `complete: true`.
- Visited the 2 notice-list pages (one initial GET and one page-selector POST), the RSS feed (20 item links), all 36 notice detail pages, and the 1 municipal Anuncios archive page. The detail pages exposed a total of 74 attachment links across 36 notices.
- The 36 electronic board records document publication dates from **2025-01-29** through **2026-12-01**, display-end dates from **2026-12-30** through **2050-12-31**, and an official notice code on each detail page. Each also exposes at least one attachment. The 10 legacy archive entries have descriptions but no explicit publication dates.
- The board and legacy archive provide no per-record category, procedure, or expediente fields in the public listing/detail markup. Those fields are therefore absent rather than inferred. New notices are emitted with `clase: pendiente` by the shared pipeline.
- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the live capture. The three planning records were written separately to `evidence/proyectos.jsonl`.

## Coverage limits

The capture covers every page exposed by the board's public selector, every item in its RSS response, every corresponding detail page, and every entry rendered on the official municipal Anuncios archive page. The official page currently presents two board pages; no year selector or additional public board archive endpoint was exposed. No page or attachment failed during this capture. The board may change its public page count over time, which the reader discovers on each run. Licences and schedule capture are disabled. The POM page verifies the adopted plan documents but exposes no reliable parcel or geometry feed.
