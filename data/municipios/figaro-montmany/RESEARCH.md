# Figaró-Montmany source research

Research and live capture: 2026-12-06.

## Municipal notices

- The town's official [Tauler d'anuncis page](https://www.figaro-montmany.cat/ajuntament/informacio-oficial/tauler-danuncis?lang=ca) describes the AOC e-Tauler and links to the board. It lists no notices itself.
- The linked [AOC e-Tauler board](https://tauler.seu.cat/inici.do?idens=813470005) redirects to [the current board frontend](https://tauler.seu-e.cat/inici?idEns=813470005). The response is an empty JavaScript application shell, not a notice list. The frontend's referenced JavaScript bundle returned HTTP 404 in the live check. The linked [notice detail route](https://tauler.seu-e.cat/detall?idEns=813470005&idEdicte=661353) also returns only the application shell. The board and its archive could not be read from the public frontend.
- As an official alternative, the municipal homepage serves an embedded `WidgetExternalRss` titled “e-Tauler” from its public `POST /widget` endpoint (`id=13`, `idpage=0`). It returns five current e-Tauler excerpts and links each record to its AOC detail page. The excerpts include subsidies, a council session, fiscal ordinances, student scholarships, and a civic-center regulation. The widget has no next-page control; its “Anar a l'e-Tauler” link returns to the inaccessible full board.
- The [transparency portal's Tauler d'edictes i anuncis section](https://seu-e.cat/ca/web/figaro-montmany/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) is another official pointer to the same municipal board, not a separately exposed list. It does not provide an archive or additional records.
- Live request sequence for the local capture: board URL (redirected to the shell), municipal homepage, then the e-Tauler widget page 0. One widget list page was visited; no pagination was exposed (`clicks: 0`). Capture wrote five unique notices to `evidence/anuncios.jsonl`; `evidence/anuncios_state.json` records `complete: false`. All five have stable AOC IDs, title, source URL, and teaser descriptions. The teaser gives four dates tied to an agreement/session (`2026-11-26`, `2026-11-02`, and `2026-10-22` for two notices), but gives no publication or withdrawal dates. The fifth has no date. Category, procedure, attachments, and expediente are not present in the accessible teaser. The details pages are also inaccessible through the current frontend.
- The notices are the union of all records exposed by the municipal widget. This is a partial capture, not a complete board snapshot: the full active board and any public archive remain unavailable. The adapter sets `truncated: true` so this gap is visible and the capture must be treated as blocked pending a readable board/archive.

The general [Butlletí Oficial de la Província de Barcelona](https://bop.diba.cat/) and the separate [Plataforma de Serveis de Contractació Pública](https://contractaciopublica.cat/) are useful discovery links, but are not included as feeds: neither is a dedicated municipal board or issue archive for this capture.

## Planning / project feed

- The official municipal [Urbanisme page](https://www.figaro-montmany.cat/tema-a-tema/235-urbanisme) exposes two modification documents and a direct link to the Generalitat's [RPUC record 247945](https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/247945/documents). This is a verified planning inventory and keeps `proyectos.enabled: true`.
- A local live read of the municipal page produced three stable project records: the two published PDFs and the POUM record. The first PDF title explicitly gives `2020-02-18`; the PMU-3 page text describes initial approval on `2025-03-31`. No geospatial geometry is linked from this inventory, so the records are not publication-ready and have no inferred coordinates.
- The municipal page also links to the [local IDE](https://sitmun.diba.cat/idelocals/?id=08134), which may help with map context but is not treated as an individual-project geometry feed.

## Reproduction

- Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_figaro_montmany` (4 tests passed).
- Notice capture: `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`; result `status: ok`, 5 rows, `truncated: true`.
- Project capture: `FigaroMontmanyAyuntamientoAdapter.backfill_proyectos` wrote 3 rows to `evidence/proyectos.jsonl`.
