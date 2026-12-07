# Villarrasa: source research

## Official announcement coverage

- Primary and dedicated official notice board: [Villarrasa electronic notice board](https://ayuntamientodevillarrasa.sedelectronica.es/board/), hosted by the municipality's Gestiona e-office. Configured through the shared `municipio.gestiona_board` reader; no topic, category, or date filtering is applied.
- Checked the [e-office landing page](https://ayuntamientodevillarrasa.sedelectronica.es/info.0), which links to the notice board.
- Checked the municipal [Publicaciones Oficiales page](https://www.villarrasa.es/es/ayuntamiento/publicaciones-oficiales/). It currently exposes no publication entries or archive links, so it is not an additional notice list.
- The municipal site links to [BOP Huelva](https://www.diphuelva.es/bop/) and other government publication channels as general publication resources. The provincial gazette is not a dedicated Villarrasa board or municipal issue archive, so it is not included in this capture. The independent procurement/profile pages are also outside scope.

## Live capture

Executed `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-06. The shared reader visited the board's initial listing page and followed 0 “Mostrar más” requests. It returned 15 unique notices, `truncated: false`, `complete: true`; evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

Available metadata: every row has its source URL and title; the shared parser also retained the source's expediente, procedimiento, categoría, descripción, and explicit publication date where shown. The 15 rows have explicit publication dates from 2025-02-13 through 2026-12-01. Category counts: Anuncios 7, Presupuesto 4, Órganos de gobierno 3, Empleo Público 1. This includes non-urbanism announcements such as employment, budget, government and subsidy notices. No end dates were present in the parsed rows. All captures are pending classification.

The board currently exposes its active list only; no public historical board archive was found in the board interface or linked municipal publications page. This is a limit of the source's exposed public archive, not a filter on topics. A later source change, unavailable pages, or reader caps will be signaled by the shared reader's `truncated` state.

## Planning feed

The municipal [Urbanismo page](https://www.villarrasa.es/es/servicios/urbanismo/) exposes two dedicated planning pages: [Adaptación parcial del planeamiento vigente a la LOUA](https://www.villarrasa.es/es/servicios/urbanismo/adaptacion-parcial-planeamiento-loua/) and [Aprobación inicial del PGOU](https://www.villarrasa.es/es/servicios/urbanismo/aprobacion-inicial-del-pgou/). The adapter records these pages and their linked municipal PDF documents. It does not infer dates or coordinates. Documents remain a documentary planning inventory (`publication_ready: false`, geometry unavailable); this is not a feed of live planning applications or individual developments. The separate [BOJA definitive PGOU publication](https://www.juntadeandalucia.es/boja/2021/4/28) is a useful official reference, but BOJA is a general regional gazette, not a dedicated municipal issue archive.

No public licence register was verified. Licences are disabled. Schedule is disabled and missing geocodes are not jittered.
