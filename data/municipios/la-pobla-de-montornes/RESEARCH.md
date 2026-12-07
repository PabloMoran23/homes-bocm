# La Pobla de Montornès — INE 43111

Verified by public GET requests on 2026-12-05. The municipal adapter captures
all records currently exposed by both official notice sources below, without
keyword, category, or date filtering. This is coverage of the accessible current
lists; the sources do not expose their older archive.

## Official notice sources

1. **Municipal e-TAULER (esPublico)**: [https://lapoblademontornes.eadministracio.cat/board/](https://lapoblademontornes.eadministracio.cat/board/)
   - The municipal transparency page, [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/poblademontornes/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis), links to this same board. The linked URL currently renders as `board//`, which resolves to the same `/board/` page.
   - One list page visited on the board, no “Mostrar més” control, zero pagination clicks. Six notices were returned. The live reader reached a recognized table with rows and no continuation control; result not truncated.
   - Available metadata: document UUID, preview URL, title, expediente, procedure, category, description, explicit publication date, PDF preview URL and “Descarregar una còpia” link. The board does not expose a separate end date. Preview documents were fetched for all six notices (HTTP 200); each exposed both a PDF preview and copy link.
   - Counts by explicit publication date: 2026-12-04 (2), 2026-11-24 (1), 2026-11-17 (2), 2025-05-23 (1). Categories/procedures include government-body meeting notices, a Carnaval bases notice, temporary employment selection results, and a census/jury notice. No topic was excluded.

2. **Municipal website Tauler d'anuncis**: [https://www.lapoblademontornes.cat/tauler-danuncis/](https://www.lapoblademontornes.cat/tauler-danuncis/)
   - HTTP 200; one page visited. The page says it publishes employment offers from municipal businesses. One offer was captured, for an aluminium carpentry technician at Aluminis Gibert. It has no documented publication/end date, expediente, or attachment link; those fields remain empty. Its complete visible offer text is retained as description.
   - No pagination, archive, or additional list control was exposed. This is a separate municipal page and is included in the union, even though its current content is an employment offer.

The transparency page is a directory/mirror entry, not a third notice list: it directs users to the e-TAULER already captured above. The e-TAULER `/info.0` URL was also checked and returns a redirect loop; it is not an archive. Neither source exposes a public older-notice archive. Older notices may therefore exist outside the public lists observed here; their absence is a coverage limitation, not evidence that no older notices exist. The general [Butlletí Oficial de la Província de Tarragona](https://www.dipta.cat/bopt/) and independent procurement services are not dedicated municipal-board mirrors and are outside this capture.

## Live capture and evidence

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory. Result: **7 notices**, 6 e-TAULER plus 1 municipal website item; 0 pagination clicks; `truncated: false`; `complete: true`. All seven records have globally namespaced stable IDs and absolute HTTPS source URLs. Six records have explicit ISO publication dates; the website offer has no date. Six e-TAULER records have expediente, procedure, category, description, and two document links. The website item has category and description, with no expediente, procedure, or attachments.

Preserved source pages, document preview pages, runner state, JSONL capture, and report in `evidence/`: `municipal-etabler.html`, `municipal-website-notices.html`, `transparency-mirror.html`, `document-<UUID>.html`, `anuncios.jsonl`, `anuncios_state.json`, and `capture_report.json`. The source requests were anonymous and read-only.

## Planning and other feeds

The municipal site links the Generalitat RPUC material for the Normes subsidiàries; this is a planning-instrument reference rather than a reliable feed of municipal project publications. No municipal project feed was verified, so `proyectos.enabled` is false. `licencias.enabled` and `schedule.enabled` remain false, and `geocode.jitter_missing` is false. No dates or coordinates were inferred.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_pobla_de_montornes`: 5 tests passed.
- Tests independently assert metadata from a real captured non-urbanism Carnaval notice, exercise shared-reader pagination across two pages, validate the currently published municipal offer text, reject unrecognized/empty website markup, and check document attachment extraction.
- Live `anuncios_runner.update`: status `ok`, 7 rows, `truncated: false`; `anuncios_state.json` reports 7 rows and `complete: true`.
