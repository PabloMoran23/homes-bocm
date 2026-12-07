# Torres de Berrellén — research and capture

## Official sources

- Municipal electronic notice board: [https://torresdeberrellen.sedelectronica.es/board/](https://torresdeberrellen.sedelectronica.es/board/). The Ayuntamiento's official site links to the electronic seat. This is a Gestiona board; the shared reader follows its “Mostrar más” pages and collects every exposed row without subject or date filters. Its rows include employment, fiscal notices, rules, procurement, grants, planning and other announcements.
- The board's listed documents are attached under the official sede's `/preview-document/<UUID>` URLs. The reader retains these links, titles, explicitly published dates, expediente, procedure, category and description.
- The municipal website also publishes its [Urbanismo page](https://torresdeberrellen.net/areas/urbanismo/), linking the current [PGOU document](https://torresdeberrellen.net/wp-content/uploads/2020/03/20160202_torresberrellen_completo.pdf). This is used for the projects inventory. No document publication date or geometry is asserted by that page.
- Aragón's official [Plataforma Urbanística de Aragón](https://idearagon.aragon.es/PUA/) and [SIUa](https://www.aragon.es/urbanismo/siua) are useful complementary planning systems. PUA describes in-process public planning instruments and a regional RSS; its current RSS contained no Torres de Berrellén record during this research. SIUa provides approved and in-force plans. These are not additional notice boards.
- The [BOPZ](https://bop.dpz.es/) is a general provincial gazette, not a dedicated municipal board/archive, so it is not separately captured. The independent national procurement profile is likewise outside this municipal capture.

## Live board capture

Captured through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. Three listing pages were visited: the initial listing and 2 “Mostrar más” requests. The public board returned 42 notices; the shared reader reported `truncated=false`. No page failures, loops, or caps were encountered. The evidence output is `evidence/anuncios.jsonl` with state in `evidence/anuncios_state.json`.

The source explicitly supplied publication dates, which the reader normalized to ISO dates from `2025-05-21` through `2026-12-03` (all 42 rows had a date). Each captured row contains its source URL and title; the board supplied expediente, procedure, category, description, and publication date for the observed rows. There were 42 distinct document UUIDs. No end dates were present in this board capture. Original categories: “Anuncios” (40) and “Ordenanzas y reglamentos” (2). Original procedures included plenary convocations (20), fiscal registers (5), contracting (4), subsidy grants (4), personnel selection (3), development planning (2), and four single entries for patrimonial contracting, normative provisions, fiscal ordinance approval/amendment, and other matters. The category and procedure text are retained as published; classification is left pending for the shared pipeline.

The sede certificate chain was rejected by the local Python CA bundle during the initial read. The official domain was reachable in a public read-only request with certificate verification disabled; the manifest sets `portal.config.insecure_ssl: true` for the shared reader. The source itself responded normally, including the complete paginated board.

Coverage is the current public municipal notice board and its exposed pages. No separate official municipal mirror or public archive was found. Notices appearing only in general provincial gazette issues or a separate procurement service are outside the requested municipal-board scope.

## Planning and other output

The municipal urbanism page verifies the current PGOU as a planning document, so `proyectos.enabled` remains true and the adapter emits that document with no inferred date or geometry. `licencias.enabled` and `schedule.enabled` are false; no reliable public license register or municipal schedule was verified. Missing geocodes are not jittered.
