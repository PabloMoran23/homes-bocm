# Vallromanes: municipal notices and planning coverage

## Official sources checked

- **Official electronic seat and notice board:** [https://vallromanes.eadministracio.cat/board/](https://vallromanes.eadministracio.cat/board/). The municipal seat's published landing page identifies this as the “Tauler d'anuncis”; the board identifies the platform as esPublico Gestiona. It is the municipal board, not a provincial gazette or a procurement-only feed.
- **Electronic seat landing page:** [https://vallromanes.eadministracio.cat/info.0](https://vallromanes.eadministracio.cat/info.0). It exposes a short, three-notice preview that overlaps the full board. It is not a separate archive/list and is not captured separately.
- **Seu-e municipal mirror/entry point:** [https://seu-e.cat/ca/web/vallromanes](https://seu-e.cat/ca/web/vallromanes). It advertises the municipal “Tauler d'edictes” and points users to the electronic seat; no independent complete notice list or archive was found there.
- **Municipal urban-planning information:** [https://www.vallromanes.cat/ajuntament/normativa/urbanisme/](https://www.vallromanes.cat/ajuntament/normativa/urbanisme/). It publishes planning documents (including the municipal plan and catalogue materials), but no reliable structured register of planning projects/expedientes was verified. Therefore `proyectos.enabled=false`.
- **Other useful municipal links:** the [profile of contractor](https://contractaciopublica.cat/) is a separate procurement service; the [Barcelona provincial gazette](https://bop.diba.cat/) is a general BOP. Neither is included in this municipal-board capture. The municipal board already contains notices relating to hiring, rules, budgets, planning, and other matters.

The legacy address `https://vallromanes.sedelectronica.es/board/` was also checked. It returned an HTTP redirect loop. The current official `eadministracio.cat` board is publicly readable, so the legacy failure does not block the capture. The board itself exposes “Veure'n més” pagination and includes older entries; no distinct public archive page or additional board was exposed.

## Capture and fields

The manifest points to the official board and uses the shared `municipio.gestiona_board` reader. A live local capture through `municipio.anuncios_runner.update` completed on **2026-12-06**:

- Board pages visited: **6** (initial page plus 5 Gestiona “Veure'n més” AJAX requests).
- Notices captured: **111 unique rows**; `truncated=false`, state `complete=true`.
- Original categories: 6 values — Òrgans de govern (52), Ordenances i reglaments (43), Pressupost (6), Anuncis (5), Urbanisme (3), and Ocupació pública (2). No category or date filters were applied.
- Original procedures: 14 values; all 111 rows include title, procedure, category, expediente, description, an absolute official `preview-document` URL, and a publication date.
- Published dates range from **2016-01-27** through **2026-12-05**. The source list had no end dates, so `fecha_fin` is absent. The preview-document URL is retained for each notice; no separate attachment field is exposed by the shared board reader.
- IDs are the shared reader's stable `gestiona-` hashes derived from the official host and document UUID. The shared runner marked all 111 new records `clase: pendiente`.
- The live sample includes non-urbanism categories (for example, two public employment notices), council records, and regulatory notices. Current coverage reflects every row exposed by the paginated board, including its older entries; it does not claim an archive beyond what that board exposes.

Raw board responses and the runner output are preserved under the job's `evidence/` directory: `board_page_00.html`, `board_page_01.xml` through `board_page_05.xml`, `anuncios.jsonl`, and `anuncios_state.json`.

The existing urban-planning page is useful for published plan documents, but it does not establish a reliable project feed. Licences and schedule remain disabled, and missing geocodes are not jittered.
