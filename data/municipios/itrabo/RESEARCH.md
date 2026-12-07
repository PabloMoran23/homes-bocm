# Ítrabo: capture research

## Official sources checked

- Municipal electronic notice board: <https://itrabo.sedelectronica.es/board/>. It is the official Gestiona board; configure and read it with the shared `municipio.gestiona_board` reader.
- The municipal website's **Tablón de anuncios** page, <https://www.itrabo.es/ayuntamiento/tablon-de-anuncios-00001>, redirects to the same official board. It is a mirror/link, not a second feed.
- Municipal transparency portal: <https://itrabo.sedelectronica.es/transparency/>. The browsed area for urban planning is <https://itrabo.sedelectronica.es/transparency/a0811ee6-8b68-4930-a2f6-2cbb241802b3/>; this is a subject specific transparency collection, not an additional complete notice board.
- Municipal planning page: <https://www.itrabo.es/ayuntamiento/plan-de-ordenacion-urbana/>. It links one file labelled “PLAN DE ORDENACIÓN URBANA DE ÍTRABO (de Prueba)”, but the actual file is named `PLAN-DE-ORDENACION-URBANA-DE-AGRON.pdf` and is a test document. This does not establish a reliable Ítrabo planning feed. `proyectos.enabled` is therefore false. The authority's general BOP feed and separate procurement service are not part of this municipal board capture.

## Capture

Live local capture was run with the specified `municipio.anuncios_runner.update` against the manifest and `manifest._output_dir` set to the absolute `evidence/` directory.

- Board URL: <https://itrabo.sedelectronica.es/board/>
- Reader: shared Gestiona reader (`anuncios.enabled: true`); not a custom adapter reader.
- Pages visited: initial board plus one `Mostrar más` Wicket AJAX page (2 requests/pages total; `clicks: 1`).
- Captured: 10 notices; 10 unique IDs; `truncated: false`, `complete: true`.
- Dates explicitly supplied by the board: 9 nonempty publication dates from 2025-01-21 through 2026-12-04; one notice had no date. Dates were normalized to ISO form. No end dates were supplied.
- Metadata: every row has title, official preview-document URL, publication category `Anuncios`, procedure, expediente value and description. No separate attachment links were exposed in the board rows. Categories/procedures and content were not filtered.
- Subject coverage includes, among others, a candidate selection/jury listing, a subsidy procedure, budget amendments, an ordinance and a public information notice; capture is the full board list, regardless of subject.
- Board archive: no archive link or historical listing was offered in the board or the municipal mirror during inspection. The live reader returned a complete active board. No independently hosted dedicated municipal mirror/issue archive was found.
- Evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` in the job workspace. Capture time in state is `2026-12-06T23:10:59.742112+00:00`.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_itrabo` passes. Tests cover a non-urbanism employment notice and two-page Gestiona pagination.
