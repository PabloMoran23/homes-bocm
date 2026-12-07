# Gimenells i el Pla de la Font: notices and planning research

Capture verified on 2026-12-06 using public, read-only HTTP access. The municipal adapter combines the Gestiona board with the dedicated AOC e-TAULER board/archive. The municipal `Avisos / Pregons` collection also links to an eAgora official channel; anonymous access to that feed is currently denied, so the combined notice state is deliberately incomplete.

## Official notice sources

1. **Municipal electronic seat / Gestiona board**
   - Seat: https://gimenellsielpladelafont.eadministracio.cat/
   - Official notice list: https://gimenellsielpladelafont.eadministracio.cat/board/
   - The municipal home page exposes this as “Tauler d'anuncis”; the board uses the shared `municipio.gestiona_board.read_board` reader and Wicket “more” pagination.
   - Live read: initial `/board/` page plus one “Més resultats” Wicket AJAX page; 19 notices total, no keyword/category/date filters, `truncated=false` for this board. All 19 included publication dates (2025-12-03 through 2026-12-04), original category, procedure, description and expediente. No end dates or attachment links are shown in the shared list rows; each row retains its official preview-document URL.

2. **Dedicated AOC e-TAULER public mirror and archive**
   - The municipal site links “Tauler Electrònic” to https://tauler.seu.cat/inici.do?idens=2591230008 (redirects to https://tauler.seu-e.cat/inici?idEns=2591230008).
   - Public board: https://tauler.seu-e.cat/inici?idEns=2591230008
   - Public list API: https://tauler.seu-e.cat/api/edictes?ens=2591230008&locale=ca
   - The public list API supports active and historic states. The adapter requests state `0` (all states), page size 100, and follows the API total through pages 0–3, then reads each public detail record for classifications and document references. It returned 381 unique notices: 87 active and 294 historic. All 381 include publication dates (2016-12-21 through 2026-10-13); 299 include an end date, 366 a subject category, 377 a document-type/procedure classification, and all 381 a description and document reference. The adapter preserves AOC detail pages, original classifications/status tags, and stable AOC document-info URLs. The Gestiona/AOC union deduplicates matching title, date and description where those fields agree.

3. **Municipal “Avisos / Pregons” and eAgora channel**
   - Municipal list: https://www.gimenells.cat/actualitat/avisos-pregons
   - RSS 1.0: https://www.gimenells.cat/actualitat/avisos-pregons/avisos-pregons/RSS
   - RSS 2.0: https://www.gimenells.cat/actualitat/avisos-pregons/avisos-pregons/rss.xml
   - Atom: https://www.gimenells.cat/actualitat/avisos-pregons/avisos-pregons/atom.xml
   - The current collection page reports no results and links to the official eAgora channel https://app.ebando.es/channel/gimenells. The app shell redirects to https://web.eagora.app/channel/gimenells; its anonymous “official feed” endpoint, https://webservice.eagora.app/v2/agora/gimenells/simple-feed/official/1, returned HTTP 403, while the public channel metadata endpoint `/v2/agora/gimenells/info/light` returned HTTP 401. No public archive or export was exposed. This is the reason `anuncios_state.complete` is false and `BoardResult.truncated` is true. The legal board and e-TAULER archive remain readable and were captured; this gap concerns the linked mobile-app feed.

The official municipal home page and the municipal transparency portal identify the electronic board and point to the e-TAULER mirror. The general BOP de Lleida and the separate contractor profile are not included: they are independent provincial/procurement services rather than the municipal board or its dedicated mirror.

## Live notice capture

`municipio.anuncios_runner.update` was run with `manifest._output_dir` set to `evidence/`. Result: 400 notices written to `evidence/anuncios.jsonl`; state at `evidence/anuncios_state.json` records 5 page actions (one Gestiona “more” request plus four AOC list pages), 400 rows and `complete: false` because of the eAgora access gap. Source-specific counts are 19 Gestiona and 381 AOC e-TAULER. All captured notices carry absolute public HTTPS source/detail links and ISO publication dates. The common pipeline marks all new rows `clase: pendiente`.

## Planning feed and project output

The municipality's transparency portal explicitly links “Planejament urbanístic” to the Generalitat's RPUC and MUC. RPUC states that it provides telematic access to the planning instruments in force across Catalonia. The municipal RPUC search is https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=25912&reqCode=cerca; its public API is https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=25912&idioma=ca&firstRecord=0&rpp=100&sortDirection=desc.

The adapter requests the full RPUC result set and retains the 18 records whose municipality field exactly matches Gimenells i el Pla de la Font; broader territorial entries returned by the register are excluded. It fetches each public expediente detail and preserves source publication/approval dates and document links. The live output is `evidence/proyectos.jsonl` (18 planning instruments, publication dates 1994-12-02 through 2019-04-05). No coordinates or project geometry are exposed by these records, so the output leaves them null and `publication_ready` false. This is a planning-instrument inventory, distinct from the notice capture.

Licences and schedule remain disabled because no public reliable register/feed for those was verified. Missing geocodes are not jittered.
