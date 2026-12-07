# Esgos: coverage research

## Official notices

- Main official municipal notice board: https://concelloesgos.sedelectronica.gal/board/
- Official electronic sede home, with its notice-board entry point: https://concelloesgos.sedelectronica.gal/info.0
- The municipal website also links to the electronic sede: https://concelloesgos.com/
- FEGAMP directory corroborates the municipality's sede URL: https://www.fegamp.gal/concello/esgos

The `/board/` page is a Gestiona board and uses the shared `municipio.gestiona_board.read_board` reader. The live capture on 2026-12-06 visited the board's first page and found four exposed announcements. There was no “Mostrar más” pager on that response, so the shared reader made zero AJAX page requests and reported `truncated: false` / `complete: true`. No public archive control was exposed on the board or the sede home page inspected. No separate municipal archive or dedicated Ourense Diputación mirror was found. The general BOP is outside this municipal capture; SIOTUGA links to the BOP publication for the approved plan, but it is a separate gazette.

Capture output preserved at `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. It contains four unique Gestiona document IDs, all pending classification. The source supplies title, expediente, procedure (`Procedemento Xenérico` for all four), original category (`Anuncios` for all four), description, publication date, and an absolute official preview-document URL. No end dates or direct attachment URLs were exposed in the board rows. The published dates are 2026-12-04, 2026-11-12, 2026-11-05, and 2025-01-01. The items include a land-registration edict, a national-resident electoral count, an inheritance-notoriety edict, and the final jury-candidate list; no subject filter was applied.

The sede front page and municipal news pages were checked as exposed official pages. The sede home links to the same `/board/`; the municipal news area is general news rather than a second formal notice board. Useful public links:

- Municipal news: https://concelloesgos.com/novas/
- Sede electronic home / board entry: https://concelloesgos.sedelectronica.gal/info.0
- General BOP Ourense: https://bop.depourense.es/portal/?lang=es (separate provincial gazette; not treated as a municipal mirror)

## Planning output

SIOTUGA is Xunta de Galicia's official municipal planning inventory. Its Galicia-wide status table has a row for INE 32031, Esgos, identifies the current instrument as a general municipal plan, and gives the definitive approval date `2009-03-24`. The adapter verifies this row at runtime and emits the current PXOM as a planning project, linking to its municipal inventory and published plan document.

- Official inventory/status feed: https://siotuga.xunta.gal/siotuga/urb?lang=es_ES
- Municipal plan inventory: https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32031
- Official plan / BOP publication PDF: https://siotuga.xunta.gal/siotuga/documentos/urbanismo/ESGOS/documents/26716no000.pdf
- Official document title and definitive approval confirmed at: https://siotuga.xunta.gal/siotuga/documentos/urbanismo/ESGOS/documents/26716me403.pdf

The output is a verified planning instrument, not an inventory of active development applications. SIOTUGA's feed provides the instrument and its approval date; no separate reliable feed of current Esgos planning cases was found. No geometry is asserted. No public licensing register or execution schedule was verified, so licenses and schedule are disabled.

## Validation

- Live `municipio.anuncios_runner.update` capture: status `ok`, four rows, zero pagination clicks, complete.
- Parser tests: `python -m unittest municipio.test_esgos` (2 tests passed), including a non-urbanism notice and two-page pagination behavior.
- The tests use static fixtures and injected fetch; they make no network requests.
