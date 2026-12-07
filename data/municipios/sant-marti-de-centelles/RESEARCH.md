# Sant Martí de Centelles: source research

## Municipal notices

- Official municipal electronic seat: https://santmartidecentelles.eadministracio.cat/info.0
- Complete current notice board: https://santmartidecentelles.eadministracio.cat/board/
- Document detail links are exposed by each board row at `https://santmartidecentelles.eadministracio.cat/preview-document/<UUID>`.
- The board is an eAdministracio/Gestiona-style Wicket listing. The shared `municipio.gestiona_board.read_board` reader successfully read its first listing and followed the exposed **Veure'n més** action. It returned 17 unique current notices in two batches (one AJAX pagination click), with `truncated=false`.
- The listing provides title/document, expediente, procedure, original category, description and publication date. Publication dates are present for all 17 capture rows; there is no explicit end date field in this listing. Document links and IDs are retained. Captures are left pending classification.
- The live capture found 17 rows with 17 unique stable IDs, spanning published dates 2025-01-24 through 2026-12-03. Original categories present: Anuncis, Edictes, Ocupació pública, Ordenances i reglaments, and Òrgans de govern. The source does not expose a distinct end date in these rows.
- The seat landing page surfaces the most recent notices but links to the same full board. The full board has search controls and no distinct public archive URL or archive tab was exposed during inspection. Historical ended notices therefore are outside the current public listing; no completeness claim is made for removed records. The reader reports completeness only for the listing response it paginates.
- A separate Seu-e portal also exposes a municipal “Tauler d'edictes” landing page: https://seu-e.cat/ca/web/santmartidecentelles. Its public page links to the electronic seat; no independent record-level notice list or archive was exposed. It is documented as a useful link, not an additional notice feed.
- The BOPB is a general provincial gazette and the Catalan procurement profile is a separate procurement service. Neither is included in this municipal-board capture.

## Planning projects

- The municipality's official Seu-e planning page points to the Generalitat RPUC search for INE 08224: https://seu-e.cat/ca/web/santmartidecentelles/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic
- Official RPUC app: https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&municipiSel=08224
- The app exposes a public JSON list endpoint at `https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica`. The adapter paginates this feed, retains only rows whose published municipality name exactly matches Sant Martí de Centelles, and preserves the RPUC instrument ID, the source's generic `data` as `fecha`, and explicitly labeled approval/publication dates when present. The live inventory returned 15 unique planning instruments; 13 exposed a generic source date, spanning 1989-04-21 through 2025-05-02, while none exposed explicitly labeled approval/publication dates. The feed contains planning instruments and historical modifications; it is not the municipal notices board.
- Generalitat description of RPUC coverage: https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/instruccions_per_a_la_consulta_i_descarrega_de_documents/

## Live capture and evidence

The requested local capture is written into `evidence/` as `anuncios.jsonl` and `anuncios_state.json`; the first public board HTML response is preserved as `evidence/board-initial.html`. The RPUC response and normalized project records are preserved as `evidence/rpuc-page-1.json` and `evidence/proyectos.jsonl`. The board run visited the initial page and one AJAX continuation; the RPUC run read one paginated API response. `anuncios_state.json` records the successful capture count and pagination status. No external service was written to.

Tests are deterministic and run with:

```sh
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_marti_de_centelles
```
