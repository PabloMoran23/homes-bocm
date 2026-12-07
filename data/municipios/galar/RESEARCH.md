# Galar municipal capture research

## Official notice sources

- [Municipal electronic seat](https://sedeelectronica.cendeadegalar.es/) identifies the authority as GALAR and links the **Tablón de anuncios**.
- [Published notices](https://sedeelectronica.cendeadegalar.es/tablondeanuncios/default.aspx) is the live municipal board. It lists notices without a subject restriction and exposes notice detail pages at `anuncio.aspx?id=…`.
- [Public board archive](https://sedeelectronica.cendeadegalar.es/tablondeanuncios/default.aspx?pub=false) is the archive view. Its public page selector exposed seven pages; all were read. The page also offers year and area selectors. The capture used the all-years/all-areas view and did not filter by either.
- [Official RSS mirror](https://sedeelectronica.cendeadegalar.es/tablondeanuncios/tablon_rss.aspx) was read and unioned by the stable notice ID with the two HTML lists.
- Detail pages link the official attachments, for example [notice 28196](https://sedeelectronica.cendeadegalar.es/tablondeanuncios/anuncio.aspx?id=28196), which links its documents at `documento.aspx?id=…&modo=guardar`.

The capture covers the municipality's own board and its RSS mirror. It does not import unrelated BON publications or the separate Navarra procurement portal. The municipal homepage links the latter as a service; it is not a dedicated mirror of the municipal board.

## Live capture

The live capture was run with `municipio.anuncios_runner.update` and `manifest._output_dir` set to the supplied `evidence/` directory. The raw local results are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Lists/pages read: one live-list page, all seven archive pages, and the RSS feed.
- Detail pages read: 204, one for each deduplicated notice.
- Total successful page requests: 213 (the eight HTML list pages, RSS, and 204 detail pages).
- Result: 204 unique notices, `truncated: false`, `complete: true`.
- Explicit publication dates: all 204; observed range 2024-09-12 through 2026-11-25. The source also gives an exposure end date for each listing record.
- Every notice had one or more attachment links (350 links total). Detail pages provide the official notice code and title.
- The live board contains notices across subjects, including bandos, employment, subsidies, public-information notices and planning. For example, the capture includes “Bando Contribución Territorial 2026/2 semestre” and “Plan participación parc. 9 pol. 4 Salinas de Pamplona.” No topic, category or date filter was applied.
- The detail/list pages do not associate the board's area-selector options with individual notice rows, nor publish a per-notice procedure or description field. Those fields remain empty instead of guessing. Titles, notice IDs, dates and attachment links are preserved.
- No HTTP failures, repeated-page loops or page caps were encountered. The archive's all-years view exposed seven pages; the oldest date returned in that view was 2024-09-12.

## Planning and other feeds

- The municipality's [urban-planning service page](https://www.cendeadegalar.es/ayuntamiento/servicios-y-telefonos-de-interes/urbanismo/) links the Government of Navarra's [SIUN municipal plan record](https://siun.navarra.es/Instrumento.aspx?tab=graf&id=5405). The municipal transparency page for [urban plans and agreements](https://www.cendeadegalar.es/transparencia/urbanismo-obras-publicas-y-medioambiente/planes-de-ordenacion-urbana-y-convenios-urbanisticos/) describes the current PGOU and maps.
- These are current-plan documentation/inventory sources, not a reliable feed of new municipal planning cases. Therefore `proyectos.enabled` is false; planning notices that the municipality publishes on its board remain in the all-subject announcement capture.
- `licencias.enabled` is false because no public register of granted licenses was verified. The seat provides application procedures, which are not a register of decisions.
- No separate municipal schedule feed was verified, so schedule capture is disabled. Missing-coordinate jitter remains disabled.
