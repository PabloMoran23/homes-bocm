# Les Masies de Voltregà — sources and capture

## Official sources

- **Municipal e-Tauler (active notices and public archive):** [Anuncis / Edictes](https://tauler.seu.cat/inici.do?idens=811730008). The municipal website and the [municipal e-office](https://seu-e.cat/ca/web/masiesdevoltrega/seu-electronica) link to this same dedicated e-Tauler instance. Its public application now serves the board at `https://tauler.seu-e.cat/inici?idEns=811730008`; the adapter uses the public JSON listing, detail and document information endpoints. It requests state `0` (all statuses) without category, subject, search, date or highlighted-only filters.
- **Municipal notices:** the official [Avisos archive](https://www.lesmasiesdevoltrega.cat/actualitat/avisos), its [Avisos RSS feed](https://www.lesmasiesdevoltrega.cat/rss/13), and each linked article/document. The RSS mirrors the archive's six records and documents their exact publication dates.
- **Municipal periodical issues:** the official [Butlletí municipal archive](https://www.lesmasiesdevoltrega.cat/actualitat/butlleti-municipal), including its `pag=2` archive page, the paginated [Publicacions RSS feed](https://www.lesmasiesdevoltrega.cat/rss/14?page=1), and each linked issue PDF. The HTML archive and RSS each expose 32 issues; the RSS supplies documented publication dates. This is a municipal publication archive, not the general BOP.
- **Verified planning feed:** the [municipal POUM page](https://www.lesmasiesdevoltrega.cat/ajuntament/normativa/urbanisme/145-pla-dordenacio-urbanistica-municipal-poum) links to the Generalitat's [RPUC record 250946](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/250946) and its [document archive](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/250946/documents). The adapter emits the POUM as a project with no inferred dates or geometry.

The municipal site also links to the separate [profile of the contracting authority](https://www.lesmasiesdevoltrega.cat/ajuntament/perfil-de-contractant/perfil-del-contractant). That procurement service is outside this municipal notice capture. A general provincial gazette is likewise a separate feed; it is not treated as an incomplete municipal board. The e-office transparency “Tauler d'edictes i anuncis” entry resolves to the same official e-Tauler and is not an additional list.

## Live capture

Run with the required local Python environment on 2026-12-05 using `municipio.anuncios_runner.update` and `manifest._output_dir = evidence/`.

| Source | Pages visited | Items captured | Detail/document metadata |
| --- | ---: | ---: | --- |
| e-Tauler all-status listing | 4 (page numbers 0–3, 100 per request) | 364 / 364 reported | 364 detail records; 743 document links, including each current public download URL and stable official metadata URL |
| Municipal Avisos HTML + RSS | 2 (one archive page and one RSS page) | 6 | All six article pages and their one linked document each; RSS dates retained |
| Municipal Butlletí HTML + RSS | 4 (two archive pages and two RSS pages) | 32 | All 32 issue pages and their one linked PDF each; RSS dates retained |
| **Deduplicated union** | **10 listing/feed pages** | **402** | **No failed pages or detail/document requests** |

The board response had 15 `ACTIU` and 349 `HISTORIC` notices. Its documented publication dates range from **2019-01-10** to **2026-12-01**; summaries/details expose titles, descriptions, categories/classifications, status tags, publication/retirement dates, document UUIDs and download links. Some records do not expose an expediente field, so it remains empty; the stable e-Tauler record ID is retained as `documento_id`. The municipal Avisos articles document dates from **2026-08-03** through **2026-11-30** and downloadable files. Bulletin RSS `pubDate` values document dates from **2014-04-01** through **2026-11-04**, which are preserved in ISO format.

The live output contained 402 unique stable IDs, including employment notices and other non-urbanism records. `anuncios_state.json` reports `complete: true`; all configured pages and detail/document requests succeeded. The evidence directory contains the captured JSON responses and municipal source page HTML. No access denial or remaining page gap was observed. Signed download URLs are time-limited by the source; each is accompanied by its stable public e-Tauler metadata endpoint.

## Coverage limits

- The public e-Tauler archive is the source's full currently exposed history; the reader has protective bounds of 100 pages and 10,000 records. The live snapshot was well below both bounds and was not truncated.
- The local “Butlletí municipal” is a periodical publication archive and is captured as one item per issue, not split into inferred notices inside each PDF. Its HTML archive and RSS are duplicate views, deduplicated by article URL.
- The public procurement profile and general BOP are intentionally separate feeds under the requested municipal-board scope. They do not make the official municipal board incomplete.
- No reliable public licence register was verified. The project feed is enabled for the linked RPUC POUM; licences and schedule are disabled, and missing-geometry jitter is disabled.
