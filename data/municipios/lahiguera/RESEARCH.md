# Lahiguera — INE 23040

## Official notice sources

- Municipal site: https://www.lahiguera.es/ — its “Tablón de Edictos” link points
  to the official electronic board at
  https://lahiguera.sedelectronica.es/board/.
- The board is a Gestiona `*.sedelectronica.es` board. It lists all exposed
  notices without subject or date filters, and uses the board's “Mostrar más”
  control for further pages. Capture uses the shared `municipio.gestiona_board`
  reader so source categories and procedures are retained.
- The board rows link each notice to its official preview document on the same
  host. Notice IDs use the shared stable Gestiona identity (`gestiona-` plus a
  hash of the source host and document UUID).
- The municipal home page exposes an “Archivo” link, but it resolves to the
  electronic catalog's “Solicitud de Consulta de Fondos del Archivo” service,
  not to an archive or historical listing of board notices. No separate public
  board archive/list was found. The municipal transparency portal is linked at
  https://lahiguera.sedelectronica.es/transparency but is not a notice-board
  mirror.
- The Boletín Oficial de la Provincia de Jaén is at https://bop.dipujaen.es/.
  It is the general provincial gazette, not a dedicated Lahiguera issue archive
  or board mirror, so it is outside this municipal capture. Independent
  procurement services are likewise outside scope.

## Live capture and coverage

Live read on 2026-12-06 using `municipio.anuncios_runner.update` with
`manifest._output_dir` set to the supplied `evidence/` directory:

- Board URL: https://lahiguera.sedelectronica.es/board/
- Requests/pages: 1 initial page and 4 “Mostrar más” requests (5 pages visited).
- Captured: 41 notices; the reader reported `truncated: false` and state
  `complete: true`.
- Documented publication dates: 41/41, from 2023-01-03 through 2026-12-02.
  No end dates were supplied in the board rows.
- All 41 include title, official preview URL, expediente, procedure,
  source category, description, and publication date. Original category totals:
  Anuncios 17; Ayudas y Subvenciones 15; Ordenanzas y reglamentos 3; Bandos 3;
  Empleo Público 2; Órganos de gobierno 1. Procedures are preserved as
  published, including Selecciones de Personal y Provisiones de Puestos,
  Certificados o Informes, Subvenciones Solicitadas a Otra Administración,
  Elecciones, Disposiciones Normativas, and the other source values.
- Every capture remains `clase: pendiente` for later classification. The full
  output and state are in `evidence/anuncios.jsonl` and
  `evidence/anuncios_state.json`.

No live source was blocked or truncated. No reliable municipal planning feed
was identified; `proyectos.enabled` is false. No granted-licence feed was
verified, so `licencias.enabled` is false. Scheduling is disabled and missing
coordinates are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_lahiguera`
passed (2 tests). Tests cover preservation of a non-urbanism notice and
multi-page board reading with a deterministic fake response.
