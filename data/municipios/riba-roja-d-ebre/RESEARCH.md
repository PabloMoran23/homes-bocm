# Riba-roja d'Ebre sources and capture

## Municipal notices

- Official municipal electronic headquarters: <https://seu-e.cat/ca/web/riba-rojadebre/seu-electronica>
- The headquarters links its **Tauler d'edictes** to the dedicated AOC e-TAULER board: <https://tauler.seu-e.cat/inici?idEns=4312510007> (legacy link redirected here from `tauler.seu.cat/inici.do?idens=4312510007`).
- The reader uses the board's public JSON list and detail endpoints at <https://tauler.seu-e.cat/api/edictes>. List requests select state `0`, which the live board API returns as the union of active and historic notices. This captures the exposed public archive as well as current notices. The reader does not filter by subject or category.
- The per-notice page is `https://tauler.seu-e.cat/detall?idEns=4312510007&idEdicte={id}`. Official document resolvers and signed files are returned by the AOC document endpoint; signed URLs are temporary, and the stable resolver URL is preserved with each attachment. The AOC evidence endpoint supplies the published file name and expediente where present.

## Live notice capture

Capture run: 2026-12-06, through `municipio.anuncios_runner.update`, with the manifest output directory set to `evidence/`.

- Board list pages visited: 10 (25 records per page; 9 subsequent pages; no page cap or failed page).
- Rows captured: 244; distinct stable notice IDs: 244; state `complete: true`, `truncated: false`.
- Public date range: 2015-04-16 through 2026-11-16. All 244 notices have a publication date; 222 expose an end/withdrawal date.
- Source descriptions: 244; AOC evidence expediente and file name: 244 each; at least one resolved attachment: 244.
- The source supplies original categories on 217 notices: Hisenda (87), Urbanisme (42), Personal (37), Organs de Govern (33), Contractació (17), and Subvencions (1). The other 27 have no subject category in the source. Original classifications and ACTIU/HISTORIC tags are retained. The e-TAULER has no separate procedure field in the API responses reviewed.
- The capture includes employment notices and other non-urbanism material. The parser test specifically covers an archived `Personal` notice, and no category or date filter is applied.
- Captured rows and `anuncios_state.json` are in the requested local evidence directory.

The official headquarters also links a historical contracting profile at <https://pdc.diputaciodetarragona.cat/riba-roja/pdc/> and a current Catalan public procurement profile at <https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&keyword=riba-roja%20d%27ebre&idCap=27386670&ambit=>. These are separate procurement services rather than municipal notice boards, so they are not merged into this capture. General BOPT issues are likewise outside the municipal-board scope.

## Planning and other coverage

- The municipal transparency page identifies the Generalitat's RPUC and MUC as official planning sources: <https://seu-e.cat/ca/web/riba-rojadebre/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic>.
- RPUC describes itself as the official register of planning instruments in force and links their source documents. Its public inventory API was queried by INE municipality selector `43125` at <https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=43125&idioma=ca&firstRecord=1&rpp=100>.
- The live RPUC result contained 18 matches in its broad query, of which 11 are explicitly for Riba-roja d'Ebre. These 11 municipal records are written to `evidence/proyectos.jsonl`; only records whose returned municipality exactly matches Riba-roja d'Ebre are retained. Source `data` values are preserved as ISO `data_rpuc` dates without assigning a publication or approval meaning. The records span 1997 through 2025. No coordinates or project geometry are inferred, and `publication_ready` is false.
- Licences and schedule are disabled because no reliable public municipal licence register or verified public schedule was established in this research.
