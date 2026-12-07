# Sant Cebrià de Vallalta: source research

## Official notices

- Main official board: [Tauler d'anuncis](https://santcebriadevallalta.eadministracio.cat/board/), hosted by the municipality's eAdministration site (the page identifies esPublico Gestiona). The manifest enables announcements and fixes this exact board URL. The adapter uses the shared `municipio.gestiona_board.read_board` reader for session-bound “Més publicacions” requests, then reads each public preview page to include its direct PDF attachment URL.
- Official transparency reference: [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/stcebria/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). The page says the source is the municipal website and describes notices currently in process; it does not expose a second notice list or archive. Its live copy is saved under `evidence/source-transparency-mirror.html`.
- The municipal [electronic-office information page](https://www.stcebria.cat/ajuntament/seu-electronica) points users to the electronic office. The board itself exposes a text search and “Més publicacions” paging, but no separate archive link or date/category feed. The reader did not submit search terms or filter categories/dates.
- The general [Butlletí Oficial de la Província de Barcelona](https://bop.diba.cat/) publishes municipal documents but is a province-wide gazette, not a dedicated Sant Cebrià board or issue archive, so it is outside this municipal capture. Independent procurement feeds are also outside scope.

## Live capture and coverage

The requested `municipio.anuncios_runner.update` run used `manifest._output_dir = evidence/` and completed on 2026-12-07. It returned `status=ok`, 27 rows, two pagination clicks, `truncated=false`, and `complete=true`. The reader visited the initial `/board/` page and made two session-bound Wicket AJAX “more” requests (`/?x=…`); each response is preserved as `evidence/source-board-001.txt` through `source-board-003.txt`. It also visited all 27 public document preview URLs and found one PDF link per notice. Those pages are preserved as `evidence/source-preview-001.html` through `source-preview-027.html`; the municipal transparency mirror response is `evidence/source-transparency-mirror.html`. The resulting `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and `evidence/capture-result.json` record the captured union and state.

All 27 notices carry a published date, original category, procedure, expediente, description, and a stable Gestiona document UUID. The published-date range is **2023-07-14 to 2026-12-02**; no publication end-date column was exposed. Original category counts: Edictes 9, Pressupost 7, Anuncis 7, Ordenances i reglaments 2, Òrgans de govern 2. The board contains notices from multiple subjects, including budget, rules, government, personnel and other municipal matters; capture is unfiltered. For example, the first notice is a subsidy award for the 2026 cart race, while later entries include the 2027 budget and fiscal ordinance changes.

Each notice's `url` is the official public `preview-document/<UUID>` URL. The adapter also records the embedded PDF as an `adjuntos` URL; all 27 documents exposed a PDF. No separate archive was linked from the board. The capture is complete for all pages offered by the unfiltered board during the live read.

## Planning and other output

No reliable, separate municipal planning/project inventory was verified. The eAdministration board does publish occasional planning-related notices (and those remain in the all-subject announcement capture), but the notice list is not a dedicated project feed. Accordingly `proyectos.enabled=false`; no project rows are fabricated. No public grants-of-licence register was verified, so `licencias.enabled=false`. Schedule capture is disabled and missing-coordinate jitter is false.
