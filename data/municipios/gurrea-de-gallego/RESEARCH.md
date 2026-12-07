# Gurrea de Gállego: capture research

## Official notices

- Main source: [Municipal electronic notice board](https://gurreadegallego.sedipualba.es/tablondeanuncios/default.aspx), hosted by SEDIPUALB@ for the Ayuntamiento de Gurrea de Gállego.
- Public archive: [Anuncios publicados / archive](https://gurreadegallego.sedipualba.es/tablondeanuncios/default.aspx?pub=false). The public page exposes a WebForms page selector with 13 pages; the live reader traversed all pages, plus the active list, and deduplicated the union by the stable notice ID in the detail URL.
- Notice detail pages expose publication/order documents. The reader retained the official notice URL and same-sede `documento.aspx` attachment URLs. The board does not display separate subject categories, expediente, or procedure fields in the listing/detail pages. It labels the area filter “Secretaría”; that is not treated as an original notice category.
- Additional official link: [RSS subscription](https://gurreadegallego.sedipualba.es/tablondeanuncios/tablon_rss.aspx). The feed exposes a smaller recent/history subset, so it was used as a discovery/check link, not as the sole capture source.
- Excluded: general BOP Huesca and independent procurement feeds. They are separate services, not dedicated municipal notice-board mirrors.

## Live capture and coverage

Capture ran through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.

- Result: `status=ok`, 46 unique notices, `truncated=false`, 12 archive page transitions, and 46 successful detail pages. The current notice list and all 13 exposed archive pages were visited.
- Source publication dates were explicitly available for all 46 records (earliest `2021-06-04`, latest `2026-12-03`); end-of-exposure dates were available for 42. Four notices have no displayed end date and were left empty.
- Captured 76 attachment links across 46 notices. Where the source provided no category, expediente, procedure, or description, those fields remain empty. No notice topics or dates were filtered.
- Output evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; all new rows remain pending classification.
- The board and its archive were publicly accessible during this capture. No access-denied or failed-page gap was observed. Completeness reflects the archive pages currently exposed by the municipal service.

## Planning / normal project output

- Verified planning feed: the [municipal PGOU page](https://www.xn--gurreadegllego-3gb.es/pgou-plan-general-de-ordenacion-urbana-) publishes a named index of current PGOU documentation, including written/graphic material and the definitive approval notice. Its municipal linked-document inventory is configured as the normal `proyectos` source, with six official document links observed in the live check.
- The [Aragón SIUa document viewer](https://idearagon.aragon.es/inventarioSIUa/ConsultaDocumento?CODEXP=CPU-22%2F2024%2F68&FECHA=23%2F07%2F2024) provides official planning decisions and is useful corroboration. It is not substituted for the municipal notice board.
- The municipal PGOU page is a document inventory, not a geospatial feed; project rows carry no inferred dates or geometry and are marked `publication_ready: false`. Licences, schedule, and missing-coordinate jitter are disabled.

## Validation

- `python -m unittest municipio.test_gurrea_de_gallego` passed (2 tests), including a non-urbanism notice and a multi-page board traversal with deduplication.
- The live project inventory check wrote six rows to a temporary file outside the repository.
