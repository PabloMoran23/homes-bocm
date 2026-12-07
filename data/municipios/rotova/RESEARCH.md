# Ròtova (46218): municipal sources

## Official notices

Primary source: [Tablón de anuncios electrónico](https://rotova.sede.dival.es/tablondeanuncios/default.aspx), part of the [official Ròtova electronic office](https://rotova.sede.dival.es/). This is a dedicated municipal board hosted by Diputació de València's Sedipualba platform. The reader collects the current public list, the platform's public archive (`default.aspx?pub=false`, “Todos los años” and all page selectors), each notice detail, and any attachment links. It does not filter by subject or category. The RSS link at [tablon_rss.aspx](https://rotova.sede.dival.es/tablondeanuncios/tablon_rss.aspx) duplicates the current board and is useful for change notifications; it exposes the three current records but not the archive, so it is not treated as an additional independent list.

The general [Boletín Oficial de la Provincia de Valencia](https://bop.dival.es/) and the [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) are separate services, not dedicated mirrors of Ròtova's notice board, and are outside this capture. Their links are useful for broader municipal publication searches but their absence does not make the dedicated board incomplete.

The list exposes announcement identifiers, titles, exposure start/end dates, details, and attached publication documents. The detail page exposes the same exposure interval, announcement code, description where entered, and file labels/links. The public board does not expose a distinct original category or procedure field; those fields are left absent. In the live capture all 114 notices had both dates, an announcement code, and at least one attachment; none had a non-empty description. Exposure start dates range from 2023-07-10 through 2026-11-25. Capture timestamps in the runner state are operational and are not represented as publication dates.

## Planning and other feeds

No live, reliable municipal planning/project inventory was verified. The [municipal urbanism section](https://antiga.rotova.es/urbanisme/) contains older news and document links, while a [transparency statement on the PGOU](https://antiga.rotova.es/transparencia/indicador-50/) is dated 2016. Neither is a maintained project register with dependable current status, so `proyectos.enabled` is false. Planning announcements that appear on the municipal board remain included in the notice capture. No public municipal licence register or schedule was verified; both are disabled.

## Live capture record

The runner output in `evidence/` records the capture rows and state. During the implementation capture, the reader visited 5 list pages: the current list (3 notices) and all 4 pages in the all-years archive (111 notices; 30, 30, 30, and 21). It then fetched details for all 114 unique notices. The current notices were not present in the expired/archive list. `anuncios.jsonl` has 114 rows and `anuncios_state.json` reports `complete: true`, `clicks: 3`, and `rows: 114`. Available notice exposure dates, codes, and attachment links are retained there. No publication category is inferred.

Coverage is limited to items still exposed in the platform's public all-years “Anuncios publicados” list and its active list. The reader marks the result truncated if either listing page, a pagination request, or a detail request fails, or if the archive exceeds its configured page cap. A separate municipal mirror or archive outside the electronic office was not found. The official BOP remains a distinct publication feed and is not included.
