# Huesa (23045) — municipal sources

## Notice capture

- Official municipal portal: <https://www.huesa.es/>. Its home page links “Tablón de Edictos” directly to the municipal seat.
- Official notice board: <https://huesa.sedelectronica.es/board/> (Gestiona, `huesa.sedelectronica.es`). The table exposes document, expediente, procedure, original category, description, and publication date. Its “Mostrar más” button loads additional rows over the same public session.
- Live capture on 2026-12-06 through `municipio.anuncios_runner.update`: 48 notices from the initial page and 4 “Mostrar más” requests (5 pages visited); the reader reported `truncated=false` and the saved state says `complete=true`.
- All 48 rows retain their source title, preview-document URL, expediente, procedure, description, original category, and explicit publication date. Publication dates range from 2024-12-10 to 2026-11-27. Counts: 40 “Anuncios”, 7 “Ayudas y Subvenciones”, 1 “Ordenanzas y reglamentos”. All 48 rows have procedure, expediente, description and publication date; none has an end date. The listing exposed preview links and no separate attachment links.
- The saved capture is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; rows stay pending classification. The board did not expose a separate public archive control. The homepage/news archive was reviewed as well; it is a general municipal news feed rather than a second dedicated notice board. No dedicated Huesa board or issue archive on Diputación de Jaén was identified. The general BOP is a separate provincial gazette and is outside this municipal capture.

## Planning output

- The official municipal page <https://www.huesa.es/blog/2026/03/10/titulo-de-prueba/> announces publication of the Plan General de Urbanización Municipal. Its text says publication in the sede and municipal Tablón de Edictos on 2026-03-09; the page itself is dated 2026-03-10.
- The adapter emits this verified plan publication as one normal project inventory record, separate from `anuncios.jsonl`. The announcement page does not itself expose linked plan documents, so document list and geometry are empty/unavailable and `publication_ready` is false. No dates beyond the two explicit publication/article dates are inferred.
- Licences and schedule are disabled. No public awarded-licence register or municipal schedule source was verified. Missing coordinates are not jittered.

## Implementation and validation

- Gestiona uses the shared `municipio.gestiona_board.read_board` reader at <https://huesa.sedelectronica.es/board/>; no category or date filters are applied.
- `python -m unittest municipio.test_huesa` passed 4 deterministic tests, including a non-urbanism employment notice and two-page pagination across different categories.
- Coverage is complete for the public rows exposed by the current Gestiona board at capture time. The site provides no confirmed historical archive beyond that listing.
