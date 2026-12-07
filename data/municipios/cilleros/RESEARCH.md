# Cilleros: official notices and planning research

## Official announcement capture

- Primary feed: [Gestiona electronic notice board](https://cilleros.sedelectronica.es/board/), linked from the [official electronic office](https://cilleros.sedelectronica.es/info.0). The board is publicly readable over HTTPS; the shared `municipio.gestiona_board.read_board` reader was used as required.
- Live read: 176 notices, first HTML page plus 17 “Mostrar más” AJAX requests (18 pages/responses total), `truncated: false`. The last response confirmed the end of the list. No filter was applied.
- Metadata in this capture: every row has its source preview URL, title, expediente, procedure, original category, description and publication date. All 176 rows have a documented publication date (range `2019-12-17` through `2026-12-06`). No row supplies an end date. Preview URLs are the official document links exposed by the board.
- Categories as displayed by the board: Anuncios 50; Órganos de gobierno 33; Ayudas y Subvenciones 31; Presupuesto 24; Ordenanzas y reglamentos 17; Urbanismo 13; Empleo Público 7; Bandos 1. Non-urbanism coverage is present, including employment, budget, council/government, aid, regulations, general notices and bandos.
- The board response has no archive/history control; it exposes the current board through the paginated “Mostrar más” list. No separate historic board archive or Cilleros-specific notice-board mirror hosted by the Diputación was found. The municipal site's [employment archive](https://ayuntamientodecilleros.es/category/ofertas-trabajo) is an auxiliary job-information section (including provincial job listings), not a second general municipal notice board. The municipal [ordinance page](https://ayuntamientodecilleros.es/ayuntamiento/descargas/ordenanzas) and [BOP Cáceres](https://bop.dip-caceres.es/) are useful references; the BOP is a general provincial gazette and is outside this municipal-board capture. The independent [contractor profile](https://ayuntamientodecilleros.es/ciudadano/administracion-electronica) is likewise outside the requested board scope.
- The live capture evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; all 176 new rows are pending classification.

## Planning output

- Verified planning page: [Plan General de Ordenación Urbana](https://ayuntamientodecilleros.es/plan-general-de-ordenacion-urbana). It identifies the PGOU and exposes an announcement plus the accompanying normative and plan drawing PDFs.
- Captured three linked primary documents: the announcement for preliminary information before initial approval, the normative document, and the OD1 alignments/zoning/heights drawing. The page labels this stage as preliminary to initial approval. It does not document a publication date for these documents or machine-readable project geometries, so dates are unset and `publication_ready` is false. No individual project inventory or reliable public licensing register was verified.
- The project capture is preserved at `evidence/proyectos.jsonl`. The manifest keeps `proyectos.enabled: true`, disables licences and schedules, and sets `geocode.jitter_missing: false`.

## Validation

- `python -m unittest municipio.test_cilleros` passed (3 tests).
- Tests cover parsing a non-urbanism “Bando” notice, preserving category/date/document ID fields, reading multiple paginated pages without category filtering, and extracting the PGOU's linked documents without inventing dates.
