# Botarell: research and capture notes

## Official sources

- [e-TAULER, Botarell](https://tauler.seu.cat/inici.do?idens=4303320002) is the municipality's electronic notice board. Botarell's [official seat information](https://seu-e.cat/ca/web/botarell/estructura-i-certificats-digitals) identifies this e-TAULER tenant (`4303320002`). The public frontend redirects to `https://tauler.seu-e.cat/inici?idEns=4303320002`; its public API is hosted at `https://tauler.seu-e.cat/api/`.
- [Municipal Edictes i anuncis archive](https://www.botarell.cat/categoria/edictes-anuncis/) is a dedicated category on the official municipal website and is included as a second source. The site advertises the same e-TAULER from its [home page](https://www.botarell.cat/).
- The [official ordinances, regulations and plans page](https://www.botarell.cat/ajuntament/serveis/ordenances-i-reglaments/) links the current POUM and static plan documents. It is not a dated feed of planning cases and does not provide a reliable planning-project inventory.
- The municipality also links the [Diputació de Tarragona's BOPT](https://www.dipta.cat/bopt/) and the [Catalan public procurement profile](https://contractaciopublica.cat/). These are general gazette/procurement services, not dedicated municipal-board archives, so they are not included in this capture.

## Feeds and coverage

The adapter reads the e-TAULER list endpoint with no category, date, title, or status filter. The request uses the tenant ID, `size=25`, and the API's unfiltered state (`state: "0"`); every page advertised by `totalPages` is read. It then reads the municipal website's category archive and each listed post page to retain article text and direct document links. Records are deduplicated by their stable source-specific IDs.

Live capture was run through `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

| Source | Pages read | Records | Explicit publication dates | Other retained fields |
| --- | ---: | ---: | --- | --- |
| e-TAULER (`etauler_botarell`) | 20 API pages, plus 496 detail responses | 496 | 2018-06-22 through 2026-11-30 (496/496) | Titles, descriptions, active/historic state, original classifications, withdrawal dates where supplied, and 497 document links |
| Municipal `Edictes i anuncis` (`botarell_web_edicte`) | 2 category pages and 12 post pages | 12 | 2015-01-13 through 2026-10-13 (12/12) | Titles, excerpts/full article text, original post categories, and 10 direct attachments |
| **Deduplicated union** | **22 list/archive pages + 508 detail/post pages** | **508** | **2015-01-13 through 2026-11-30** | All records are left `clase: pendiente` by the shared pipeline |

The e-TAULER archive includes older and current notices, including employment, subsidies and other categories. The capture preserves its classification labels verbatim in `clasificaciones_originales` and also exposes their original labels under `categoria`. `fecha_fin` is populated from the board's documented withdrawal date; missing values remain null. File/expediente is not independently supplied in the list response, so `expediente` is left null. The board detail endpoint exposes attachments; the adapter retains stable public document-info URLs. The web archive posts provide article pages and file URLs where present.

## Partial coverage

The municipal WordPress category advertises three pages. Page 1 yielded 12 posts. Page 2 repeated the same 12 URLs; page 3 was also checked and repeated the same records. The adapter detects this repeated page content and sets `BoardResult.truncated=True`, so `evidence/anuncios_state.json` correctly has `complete: false`. All 12 unique posts exposed by the category were retained, but the pagination loop means the combined board capture is conservatively marked partial. e-TAULER itself completed all 20 pages without a list or detail failure.

No additional dedicated Botarell announcement mirror was identified. The municipal website is on a WordPress archive and e-TAULER is an AOC-hosted dedicated official mirror. General BOPT issues and the separate contracting platform remain useful links for research but are outside this municipal-board capture.

## Planning and other project settings

`proyectos.enabled` is false because no reliable, dated public planning-case feed or register was identified. The municipal POUM/ordinances page provides static normative documents rather than a live or archived case feed. Planning notices published in the e-TAULER are still captured as announcements. `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false.
