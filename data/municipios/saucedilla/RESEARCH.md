# Saucedilla municipal notices and planning sources

Research and live capture completed 2026-12-07. The evidence and runner output are in the job's `evidence/` directory.

## Notice sources

1. **Active electronic municipal board (Gestiona):** [https://saucedilla.sedelectronica.es/board/](https://saucedilla.sedelectronica.es/board/). The official seat homepage redirects to `/info.0`, identifies Gestiona, and exposes this board. It lists all subjects without a category filter. The shared `municipio.gestiona_board.read_board` reader performed one session-bound “Mostrar más” request: 14 notices across the opening page and one AJAX continuation. All 14 included a publication date, expediente, procedure, and original category. None exposed an end date. The reader reached the end (`truncated: false`).
2. **Municipal public archive mirror:** [https://www.saucedilla.es/tablon-de-anuncios](https://www.saucedilla.es/tablon-de-anuncios). This is linked from the municipality's own homepage and exposes 100 dated notice cards, including employment, budgets, aid, orders, public works, and other subjects. The page has no next-page control or further archive link. The adapter fetched the 100 linked municipal detail pages. All 100 had a publication date and a document link; archive detail pages did not provide structured original categories, procedures, or expediente fields. Dates range from 2020-12-14 to 2026-11-29. No page or detail fetch failed.

The two sources yielded 114 records in the union: 14 active board records plus 100 archive records. Stable IDs are source-specific (Gestiona document UUID or municipal archive asset ID); recognized identical BOP references and identical titles are merged while retaining the board row and mirror URL/attachment metadata. The archive's linked BOP documents are retained as attachments, not crawled as an independent BOP feed. Capture status is complete (`evidence/anuncios_state.json`, `clicks: 1`, `rows: 114`).

Source evidence is preserved as the fetched board and archive listing HTML, all 100 archive detail HTML pages, and `evidence/source/capture_sources.json`. Parsed capture output is `evidence/anuncios.jsonl`; runner summary is `evidence/live_update_result.json`.

## Other links reviewed

- The municipal [PGOU page](https://www.saucedilla.es/plan-general-de-ordenacion-urbana-pgou-) and the municipality's linked urbanism section were reviewed. These pages returned no planning inventory or linked plan documents. The PGOU page is an empty landing page, not a current project feed. Accordingly `proyectos.enabled: false`; planning notices still enter the all-subject notice capture above.
- The municipal seat links the [Bando Móvil public feed](https://www.bandomovil.com/saucedilla), which is a general municipal communication channel rather than an official notice-board/archive mirror. It can be useful for local service alerts, but is not treated as an additional legal publication list.
- The [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/bop/index.html) is a general provincial gazette, not a dedicated Saucedilla issue archive, so it is outside this municipal capture. The municipal archive's own BOP links remain available on each captured record. The separate procurement/profile service linked from the seat is likewise outside the notice-board scope.

No access gaps, page loops, or configured caps were encountered. `licencias.enabled`, `schedule.enabled`, and `proyectos.enabled` are false; `geocode.jitter_missing` is false.
