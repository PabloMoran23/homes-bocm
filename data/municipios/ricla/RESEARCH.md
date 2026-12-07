# Ricla municipal sources

## Official notices

- **Official electronic notice board:** [https://ricla.sedelectronica.es/board/](https://ricla.sedelectronica.es/board/)
- **Sede landing page and board link:** [https://ricla.sedelectronica.es/info.0](https://ricla.sedelectronica.es/info.0)
- The sede identifies itself as Ricla's electronic office and exposes its “Tablón de anuncios”. The board is Gestiona, so the manifest enables `anuncios` with the official board URL and uses the shared `municipio.gestiona_board.read_board` reader.
- The December 6, 2026 live read loaded one board page and made zero “Mostrar más” requests. It returned **5 notices**, all retained without category, subject, or date filtering. No further-page control or public archive list was exposed in that board response. The reader reported `truncated: false`; runner state reports `complete: true`.
- The captured notices have explicitly published dates **2026-12-03, 2026-11-25, 2026-11-17, 2026-10-21, and 2024-12-27**. Source metadata includes title, description, expediente, procedure (`Procedimiento Genérico`), category (`Anuncios`), publication date, and an official preview-document URL. No end dates or attachment links were listed in the board rows.
- Subjects include employment selection and a juror list, among others; the juror-list notice verifies that capture is not restricted to urbanism. The pipeline marks every captured notice `clase: pendiente`.
- Live evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Other official Ricla pages checked

- [Municipal website](https://www.ricla.es/) links to the electronic office and has a separate “Licitaciones Municipales” navigation item. The separate procurement feed is outside this municipal notice-board capture.
- [Municipal Urbanismo page](https://www.ricla.es/tu-ayuntamiento/areas/urbanismo/) publishes “PGOU Término Municipal” documents, including planning maps. This is static plan documentation, not a current, reliable inventory or feed of planning cases and their publication history. Therefore `proyectos.enabled: false`; this does not disable notice capture, including any planning notices published on the board.
- [Municipal ordinances and regulations](https://www.ricla.es/tu-ayuntamiento/ordenanzas-y-reglamentos/) is a useful subject-specific reference page, but it does not appear to be a complete official notice board or archive and is not treated as an additional notice feed.
- The general [Boletín Oficial de la Provincia de Zaragoza](https://bop.dpz.es/) and separate procurement listings are not included: neither was verified as a dedicated Ricla board or municipal issue archive. No dedicated DPZ-hosted mirror/archive was exposed by the checked Ricla pages.

## Coverage and validation

- Live capture: 5 notices, 1 board page, 0 pagination clicks, no reported gaps or failed pages; page's exposed list was fully read.
- The current board exposes the notices shown there. No archive endpoint was identified; historic records beyond the board's exposed list are not claimed.
- Parser tests cover a non-urbanism notice, ISO conversion of an explicit date, and reading successive pages through the shared reader.
- `python -m unittest municipio.test_ricla` passed (2 tests) with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.
