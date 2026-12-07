# Es Migjorn Gran: official notice coverage

Capture reviewed: **2026-12-06**. All public notice records remain pending classification in the shared pipeline.

## Sources checked and captured

- [Municipal Tauler d'anuncis](https://www.ajmigjorngran.org/es/Tablon_de_anuncios/3146) — one public page, no next-page control. Its `TAULER D'ANUNCIS` table yielded 27 notices. The reader also captures the same page's official `CONTRACTACIÓ`, current and previous employment, and `INFORMACIONS VARIES` lists. It deduplicates repeated desktop/mobile copies and records repeated in other municipal lists.
- [Public employment offers](https://www.ajmigjorngran.org/ca/ocupacio/4328) — checked as a separate official archive; its three records overlap the municipal page and deduplicate in the union.
- [Temporary employment notices](https://www.ajmigjorngran.org/ca/feina/4358) — checked separately. The council says temporary employment edicts are placed on the general notice board; no separate rows are exposed on this page.
- [Menorca Carpeta Ciutadana notice board](https://www.carpetaciutadana.org/esmigjorn/Tauler/EdictesX.aspx?IDIOMA=2) — dedicated official mirror hosted by the Consell Insular de Menorca. The live anonymous request returned a self-redirect loop (HTTP 302 to the same URL); the reader marks the result truncated and keeps municipal notices. Example indexed municipal mirror publication evidence: [record in the Consell's notice register](https://www.carpetaciutadana.org/Cime/Tauler/RegPublicacio.aspx?IDIOMA=2&Id=0FAA448F-C1E2-472C-923E-30C2DB154C7D).
- [Municipal urban-planning information](https://www.ajmigjorngran.org/ca/planejament/4332) — a static “Planejament urbanístic” page linking to the [Govern de les Illes Balears MUIB](https://muib.caib.es/mapurbibfront/normativa_triar_pla.jsp?municipi=es%20Migjorn%20Gran). MUIB returns a structured “instruments existents” inventory with its “només planejaments vigents” filter selected. The adapter captures this verified current-plan catalogue into the separate project output; it does not claim that these are new project notices or provide linked geometry. Board-published planning notices also remain in the announcement capture.
- [Municipal contracting profile link](https://contrataciondelestado.es/wps/poc?uri=deeplink:perfilContratante&idBp=ShOmDzuOoi5vYnTkQN0%2FZA%3D%3D) and the [general BOIB](https://www.caib.es/eboibfront/) are useful references but are separate services, not dedicated municipal-board or issue archives. They are not reported as missing board coverage.

## Live capture

`municipio.anuncios_runner.update` ran with `manifest._output_dir = evidence/`. It successfully fetched the three municipal pages above (the main board and two employment pages), then attempted the official Carpeta Ciutadana mirror. State is `complete: false` because that mirror redirected in a loop; `anuncios.jsonl` contains the successfully captured union.

- Captured: **91 unique notices**; **27** from the main board table, **2** from the municipal contract-notice list, **17** current-employment entries, **32** previous-employment entries, and **13** general-information notices. The separate public employment archive added no new rows after deduplication.
- **90** records have attachment links (**322** attachment links total). Source headings are preserved in `categoria`; source table cells remain in `celdas`. The source exposes no procedure field separate from its published title/list columns.
- Explicit publication dates were present on **20** records, from **2025-05-31** to **2026-11-26**. Explicit end/deadline dates were present on **51** records. One source cell literally says `09/07/0026`; it is preserved as `0026-07-09` rather than silently corrected. Most undated records remain undated.
- One page was available at the municipal board URL and no pagination control was exposed there. Employment pages were separately read; the mirror remains an explicit gap. Adapter pagination follows visible next-page links and marks caps, loops, and failed pages truncated.

## Planning output

The MUIB list yielded **14 current planning instruments** across Normes Subsidiàries, Pla Parcial, Catàleg d'elements i espais protegits, and Estudi de detall. Entries have source titles and official listing URLs; MUIB did not expose publication dates or per-entry geometry in the listing. Project records therefore leave dates and coordinates empty and set `publication_ready: false`.

The live artifacts and saved source HTML are in `evidence/municipal-board-source.html`, `evidence/employment-public.html`, `evidence/employment-temporary.html`, `evidence/urbanisme-source.html`, `evidence/urbanisme-normes-source.html`, `evidence/muib.html`, `evidence/anuncios.jsonl`, and `evidence/anuncios_state.json`.

Licences and scheduled ingestion are disabled. `geocode.jitter_missing` is false. No coordinates or dates were inferred from titles or external publications.
