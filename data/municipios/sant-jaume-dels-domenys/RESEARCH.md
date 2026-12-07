# Sant Jaume dels Domenys: source research

## Notice sources

1. **Current electronic notice board:** [https://santjaumedelsdomenys.eadministracio.cat/board/](https://santjaumedelsdomenys.eadministracio.cat/board/). The municipality links to this board from its [Edictes, Bans i Anuncis page](https://www.santjaumedelsdomenys.cat/edictes-bans-anuncis.aspx), which says updated publications are available on the electronic board. The board is a Gestiona table and exposes title, expediente, procedure, category, description, publication date, and preview-document URL. The shared `municipio.gestiona_board.read_board` reader is used for it.
2. **Municipal public archive:** [https://www.santjaumedelsdomenys.cat/edictes-bans-anuncis.aspx](https://www.santjaumedelsdomenys.cat/edictes-bans-anuncis.aspx). The page has a three-page archive. Its listing contains all notice types together; the adapter follows every `Següent` page and visits each linked notice detail to collect the displayed publication date, description, and attachment links where available. Categories such as `ANUNCI`, `BAN`, `DECRET`, `EDICTE`, and `NOTA INFORMATIVA` are retained from the published title prefix.
3. The municipal [Tauler d'anuncis page](https://www.santjaumedelsdomenys.cat/tauler-danuncis.aspx) is a navigation page pointing to the same electronic board, not a third listing. It is not separately counted.

The general [Butlletí Oficial de la Província de Tarragona](https://www.diputaciodetarragona.cat/ebop/) and the separate [Catalan public procurement profile](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&keyword=sant+jaume+dels+domenys&idCap=32908932&ambit=5&) are useful official links, but are not dedicated municipal notice boards/gazettes, so they are outside this capture. The municipal [Butlletins municipals](https://www.santjaumedelsdomenys.cat/butlletins-municipals.aspx) page is a newsletter archive rather than an official notice publication list.

## Planning source

The official [Urbanisme inventory](https://www.santjaumedelsdomenys.cat/urbanisme.aspx) lists 16 named planning/urbanisation documents and links each to a municipal document page. It is captured as the municipality's project/document inventory. These pages do not provide verified project geometry; the adapter does not infer dates from date-coded URLs. Project records therefore have no invented dates or coordinates and are not marked publication-ready. The source page is a one-page inventory; it reports page 1 of 1.

## Live capture and coverage

Live read performed on 2026-12-06 through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to `evidence/`:

- Electronic board: 1 listing page, 9 records, no `Mostrar más` pagination control. Publication dates range from 2025-03-31 to 2026-11-30. All 9 expose expediente, procedure, source category and description.
- Municipal archive: 3 listing pages (20 + 20 + 9 notices), reached through the page's official `Següent` links on `revcms_render.aspx` (the `pag` parameter advances from 1 to 3). The reader attempted all 49 detail pages; 48 succeeded and one returned HTTP 404: [https://www.santjaumedelsdomenys.cat/20140710/ban-100714-decret-141/14-tractament-dades-aqualia.aspx](https://www.santjaumedelsdomenys.cat/20140710/ban-100714-decret-141/14-tractament-dades-aqualia.aspx). Its listing title and URL are retained, but its date, description and attachments could not be verified.
- Union: 58 notices (9 board + 49 archive), with no duplicate records observed. Across the capture, 57 have a displayed publication date, 57 have a description, and 36 expose attachment links. Dates span 2013-11-22 to 2026-11-30. Archive dates are taken from the date displayed on each detail page; the unavailable 404 item has no date assigned. Procedure and expediente fields are present on the 9 current board records. Archive title prefixes are preserved in `categoria` where present.
- State: `evidence/anuncios_state.json` reports 58 rows and `complete: false`; `truncated: true` is intentional because the one official detail page failed. The remaining records are kept for review and the notice pipeline marks them pending classification.
- Planning inventory check: 16 records parsed from the one official Urbanisme listing page. No geometry or explicit publication dates were present in the inventory listing.

The failed detail is a verified coverage gap, not an access denial for the board or archive listing. No access credentials or write operations were used.
