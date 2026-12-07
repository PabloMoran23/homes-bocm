# Salinas — INE 03116

Live verification: 2026-12-06. The municipality's official electronic sede is
Gestiona. The configured shared reader captured 23 active notices without
truncation. New records remain pending classification.

## Official sources

- [Official Gestiona notice board](https://salinas.sedelectronica.es/board/) —
  HTTP 200; first response contains 20 notices and a “Mostrar más” control. One
  Wicket request returned the remaining 3. The board exposed no archive or
  additional notice list in its page links during this review. The shared
  Gestiona reader's live result was `clicks: 1`, `truncated: false`.
- [Salinas electronic sede](https://salinas.sedelectronica.es/) — the official
  sede linked by the [Diputación de Alicante municipal directory](https://datos.diputacionalicante.es/sedes-electronicas/).
- [Municipal website](https://www.salinas.es/) — a separate paginated general
  news archive, not a dedicated notice board. Its articles can be useful context;
  this capture uses the official sede board as the notices source.
- [Municipal Urbanismo page](https://www.salinas.es/urbanismo) — links to
  [current planning](http://213.201.123.34/ayuntamientos/salinas/planeav.htm)
  and [planning in progress](http://213.201.123.34/ayuntamientos/salinas/planeat.htm).
  Both legacy HTTP pages timed out on direct verification (10-second timeout).
  No reliable municipal planning feed was verified, so `proyectos.enabled` is
  false. No project, geometry, or coordinate is inferred from the links.

The capture covers municipal notices exposed by the official board, including
employment, procurement, subsidies, government and financial notices, without
filtering on category, title, or date. General BOP Alicante issues and separate
procurement-service feeds are not municipal-board mirrors and are outside this
capture. The municipal news archive is also not a dedicated notice archive.

## Capture inventory

Live local run via `municipio.anuncios_runner.update` with
`manifest._output_dir` set to the requested `evidence/` directory:

- 23 records from 2 board pages (20 initial rows plus 3 added by the Wicket
  “Mostrar más” request); complete state, 0 truncation.
- Explicit publication dates on 23/23 records: earliest `2023-06-29`, latest
  `2026-11-24`. No record supplied an explicit end date.
- Original board categories: Anuncios (8), Ayudas y Subvenciones (8), Empleo
  Público (3), Órganos de gobierno (3), Bandos (1).
- Original procedures were retained on all 23 records. Counts include
  Subvenciones Solicitadas a Otra Administración (8), Información
  Económico-Financiera (4), Órganos Colegiados (3), Contrataciones (2),
  Selecciones de Personal y Provisiones de Puestos (2), and four other
  procedure values with one record each.
- Every record has a title, stable Gestiona identity/document ID, official
  `preview-document` URL, expediente, category, description, procedure, and
  publication date. The shared reader does not return separate attachment URLs
  or end dates; each document's official preview URL is preserved as `url`.

Evidence retained in `evidence/`: `board-first-page.html` (official first-page
HTML), `anuncios.jsonl` (23 captured records) and `anuncios_state.json` (board
URL, capture time, page-click count and completeness).

## Validation and limitations

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_salinas` — 4 tests passed, including an
  employment/non-urbanism notice and multi-page union/pagination.
- Live reader update — `status: ok`, 23 rows, 1 additional-page click,
  `truncated: false`.
- The board exposes only the notices visible through its current paginated
  listing. No separate public historical archive was linked from the board.
- Licences and schedule remain disabled. The municipal pages verified in this
  review provide no reliable public licence register or planning feed.
