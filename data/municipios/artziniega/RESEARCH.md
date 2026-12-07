# Artziniega municipal notices research

## Sources checked

- Official municipal eSede / eXperta URL: <https://udalenegoitza.araba.eus/experta/artziniega>. The public GET returned HTTP 404 on 2026-12-06. The same URL is linked by official BOTHA notices and the Euskadi public-employment record. This is the advertised active notice board, so its contents and any public archive could not be enumerated.
- Official municipal website: <https://artziniegakoudala.eus/>. Anonymous GET returned HTTP 403 with a Cloudflare challenge. Search-indexed municipal articles point back to the eSede, but do not expose an all-notices list.
- Official BOTHA archive and advanced search: <https://www.araba.eus/botha/Inicio/SGBO5001.aspx?Idi=es> and <https://www.araba.eus/botha/Busquedas/SGBO5016.aspx?Idi=es>. This is a legitimate official alternative for notices published in BOTHA. The adapter searches the local-administration section for “Artziniega”, follows every result page, and retains entries whose official issuer hierarchy is AYUNTAMIENTO DE ARTZINIEGA. It captures the bulletin date, issue and notice number, title, source HTML, source PDF, and document text. BOTHA is not asserted to contain the board's complete active record; it is only a fallback archive, so each capture is marked truncated while the eSede remains unavailable.
- Useful urbanism links: municipal PGOU information at <https://artziniegakoudala.eus/es/16-noticias/3689-revision-del-plan-general-de-ordenacion-urbana-de-artziniega> and the official BOTHA 2024 advance notice at <https://www.araba.eus/botha/Boletines/2024/071/2024_071_02017_C.pdf>. Neither is a reliable, routinely refreshed planning feed.
- The general BOTHA issue search is not treated as an all-purpose provincial feed. The reader retains only the municipal issuer records from the official local-administration search result hierarchy. Separate Euskadi procurement records and general provincial notices are outside this capture.

## Capture method and coverage

The custom adapter makes a read-only request to the eSede URL, then queries BOTHA's public advanced-search form with the local-administration section and the full-text term “Artziniega”. It follows the ASP.NET next-page control until the archive says there are no more pages, filters by the exact issuer hierarchy, and opens each matching official HTML notice. The stable ID is derived from the BOTHA year, issue and notice number. Dates are emitted only from the date displayed in the official result row. The official PDF is retained as an attachment when exposed.

On 2026-12-06 the official eSede returned HTTP 404 (`https://udalenegoitza.araba.eus/experta/artziniega`). The municipal website returned HTTP 403. BOTHA search remains publicly accessible. A successful BOTHA fallback capture does not clear the board gap and must remain `truncated` / blocked until the official active board or a complete official replacement is available. If BOTHA itself cannot be read, the live capture is blocked with the reported exception and source URL.

The municipal planning-project feed is disabled (`proyectos.enabled: false`) because the municipal source did not expose a verifiable current planning feed to anonymous access. Licences and schedule are disabled; missing coordinates are not jittered.

## Live capture record

Live `municipio.anuncios_runner.update` completed on 2026-12-06 and wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Captured 260 unique BOTHA notices, pending shared-pipeline classification.
- Visited 10 archive result pages (9 next-page actions), then opened 260 official HTML notice pages. Every returned record had its own BOTHA notice number, displayed publication date, source HTML link, official PDF attachment, issuer path, and document text.
- Dates present on all 260 rows span 2017-03-15 through 2026-12-04. No publication/end dates beyond the displayed BOTHA issue date were inferred.
- Active board result: HTTP 404 from `https://udalenegoitza.araba.eus/experta/artziniega`; it could not be enumerated. The runner state is `complete: false` (`truncated: true` from the reader), so this adapter is **blocked**, despite the non-empty official archive fallback.
- The archive query is a municipality-filtered subset of BOTHA rather than a replacement for the active eSede board. Captures cannot be considered complete while the eSede is unavailable.
