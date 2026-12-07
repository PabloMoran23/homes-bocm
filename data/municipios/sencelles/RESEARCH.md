# Sencelles

## Official announcement sources

- [Electronic notice board](https://sencelles.sedelectronica.es/board/) is the primary official board and runs on Gestiona. The adapter calls the shared `municipio.gestiona_board.read_board` reader, which uses the board's “Més publicacions” AJAX paging. The live read retrieved all 77 rows: the first page plus 7 additional requests, with no repeated-page loop or cap reached.
- [Bans i Edictes](https://www.sencelles.cat/bans/) is the municipality's own public archive. Its single page exposed 283 distinct linked municipal publications/documents, including links hosted on Dropbox and Google Drive. The parser retains every public HTTP(S) link in the page content, with the link text (or linked filename where the page gives no text), URL, and page category; it does not select by subject or date. The page also groups supporting files for some planning matters, so those linked documents are retained as exposed archive items.
- [Borsa de Treball](https://www.sencelles.cat/borsa-de-treball/) is a dedicated municipal employment archive. Its single page exposed 27 distinct linked publications/documents. All are retained with the page's original category label and source link.

Both archive pages were reachable without authentication. They do not expose publication dates, expediente numbers, or procedure fields for their linked documents. No dates are inferred from filenames. They expose direct document URLs where provided.

## Other links checked

- The [municipal NNSS page](https://www.sencelles.cat/urbanisme/nnss/) exposes planning rules, maps, and historical modification files, including past participation/approval documents. It is a static document archive, not a reliable, current, complete feed of planning cases. Therefore `proyectos.enabled` is `false`; the page was preserved as source evidence.
- The [Perfil del Contractant](https://www.sencelles.cat/perfil-del-contractant-2/) points to the municipality's contract search. It is a separate procurement service, outside this municipal notice-board capture.
- The [BOIB general gazette](https://www.caib.es/eboibfront/) publishes municipal items among general autonomous gazette issues. It is not a dedicated Sencelles mirror or issue archive, so individual general-gazette issues are not crawled here. The board contains municipal notices that refer to BOIB publications.
- No dedicated Sencelles notice mirror hosted by the Consell de Mallorca was found in the official pages checked.

## Live capture and evidence

Captured 2026-12-07 using the required local environment and `municipio.anuncios_runner.update`, with `manifest._output_dir` set to `evidence/`.

- Result: `status=ok`, 387 records, `truncated=false`, `complete=true`.
- Board: 8 HTML/AJAX page requests total (initial page plus 7 “Més publicacions” requests), 77 records.
- Bans i Edictes: 1 page, 283 records.
- Borsa de Treball: 1 page, 27 records.
- The 387 output IDs and URLs are unique. All records remain pending classification.
- The board explicitly supplies publication dates for 77 records. The observed dates range from 2022-10-13 through 2026-12-04; there are 16 distinct dates. It also supplies titles, preview-document URLs, expediente, procedure, category, and description for all 77 rows; no closing dates were exposed in the current listing.
- The archive pages supply titles and public document links but no publication dates, expedientes, or procedure metadata. The page category labels are retained as `Bans i Edictes` and `Borsa de Treball`.
- Evidence files in `evidence/`: saved HTML and resolved URLs for the board's initial page and all 7 AJAX pages, both archives, and NNSS page, plus `anuncios.jsonl` and `anuncios_state.json` from the live runner capture.

No live-source gaps were observed in the three captured lists. General BOIB issues and the separate procurement search remain outside the defined municipal capture scope.
