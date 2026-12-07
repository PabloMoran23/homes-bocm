# Sant Jaume d'Enveja: source research

## Municipal notices

- Primary source: [official electronic notice board](https://santjaume.eadministracio.cat/board/), the municipal Gestiona board.
- Official dedicated mirror/reference: [Sant Jaume d'Enveja transparency portal, Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/santjaumedenveja/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). The portal describes notices and other normative procedures currently in process and links to the municipal eAdministration source.
- The board is captured with the shared `municipio.gestiona_board.read_board` reader. It preserves all listed categories and original procedure/category fields; new rows remain pending classification.
- Live run: `municipio.anuncios_runner.update` with `manifest._output_dir` set to the supplied `evidence/` directory. Result: 8 rows, 0 “Mostrar más” clicks, `truncated=false`, `complete=true`. One page was fetched and preserved at `evidence/board_initial.html`; normalized output and state are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- All 8 rows include an absolute source document URL, title, expediente, procedure, category, description and documented publication date. Publication dates range from 2025-12-22 through 2026-12-04. Captured original categories: `Anuncis` (3), `Ajudes i Subvencions` (3) and `Pressupost` (2). Examples outside urbanism include the 2026 credit-modification notice, shop-subsidy notices and the 2026 tax collection calendar. The board listing included no end dates or attachment links beyond each document preview URL.
- The direct board route was readable. The separate portal root `https://santjaume.eadministracio.cat/` produced a redirect loop in the local HTTP client, so the verified board route is configured directly. The board page had no exposed archive link or “more” control at capture time. No separate municipal archive was found in the official portal. A general provincial gazette or independent procurement profile is not included in this municipal-board capture; procurement notices present on the board itself are included.

## Planning output

- The municipality's [official planeamiento page](https://seu-e.cat/es/web/santjaumedenveja/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) explicitly links to the Generalitat's [RPUC planning register](https://planejamenturbanisme.territori.gencat.cat/rpucportal/) and [MUC map](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43902&set-locale=ca).
- The adapter uses RPUC's public basic-search endpoint (`https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica`) with INE 43902, reads all result pages, and retains records whose municipality is exactly Sant Jaume d'Enveja. One page of 20 search results yielded 6 municipal records. This is separate from announcement capture.
- The verified planning capture is `evidence/proyectos.jsonl`: the current POUM, three POUM modifications, a PMU-9 and an urban-planning agreement. Four records documented an RPUC date (2013-01-16, 2015-07-02, 2021-05-26 and 2021-12-13); no date was supplied for the agreement. RPUC provides no verified project geometry or attachment URLs in the basic result, so geometry remains null and records are not publication-ready.
- MUC is a map/visualization reference rather than a separate project inventory. Licences and schedule remain disabled; no public awarded-licence register or execution schedule was verified. Missing geocodes are not jittered.

## Validation

- `python -m unittest municipio.test_sant_jaume_d_enveja`: 2 tests passed. Tests cover a non-urbanism budget notice, source metadata/date parsing, and two-page shared-reader pagination with stable deduplication.
