# Padrenda — INE 32056

Live verification completed 2026-12-06. The public electronic sede is Gestiona.
The announcement capture uses the shared Gestiona reader and leaves all five
captured notices pending classification.

## Official sources

- https://padrenda.sedelectronica.es/board/ — official municipal notice board,
  HTTP 200. The listed rows expose title, expediente, procedure, original
  category, description, publication date and official preview-document URL.
  The initial request exposes five notices and no “Mostrar más”/pagination
  control. No archive or historic-board link appears on the board page. The
  oldest currently exposed notice is dated 2025-03-07; this describes the page's
  observed scope and does not imply a date filter was applied.
- https://padrenda.sedelectronica.es/ — official sede home. Direct requests to
  `/`, `/info` and `/info.0` redirected in a loop during verification; the
  official `/board/` endpoint itself is directly accessible. The municipal
  website links to the electronic sede.
- https://www.concellodepadrenda.com/sede-electronica/ — municipal website's
  link to the electronic sede. The main municipal site is not a second official
  notice-board list.
- https://bop.depourense.es/ — official general BOP de Ourense, useful context.
  The board contains notices whose titles explicitly refer to BOP 227 and whose
  text concerns municipal credit modifications. The general BOP was not ingested
  as a second feed because it is a provincial gazette, not a dedicated Padrenda
  board/archive. The municipal board's own entries are included.
- https://vivendaeinfraestruturas.xunta.gal/es/transparencia/procedementos-informacion-publica/urbanismo-territorio
  — Xunta official public-information archive. Its Padrenda-specific entry is
  “Plan básico municipal del Ayuntamiento de Padrenda (Ourense)” and exposes the
  DOG notice and a ZIP with source documentation. The documented publication
  date is 2021-04-21. The SIOTUGA catalogue at
  https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES currently identifies Padrenda
  (32056) as “Plan Básico Autonómico” and “Sen planeamento xeral”; therefore the
  public-information case is captured as a source-backed planning record, not as
  proof of an approved municipal general plan. No reliable geometry is exposed
  by the inspected case page, so project publication readiness is false.

## Capture and metadata

- Feed: `https://padrenda.sedelectronica.es/board/` via
  `municipio.gestiona_board.read_board`; one page visited, zero pagination clicks,
  five unique notices, `truncated: false` / `complete: true`.
- Categories preserved as published: four `Anuncios`, one `Empleo Público`.
  Procedures: two `Modificacións Orzamentarias`, two `Procedemento Xenérico`,
  one `Planificación e Ordenación de Persoal`. Captured descriptions and
  expediente values are in `evidence/anuncios.jsonl`.
- Explicit notice dates observed: 2026-11-27 (two), 2026-11-12, 2025-09-26 and
  2025-03-07. No missing date was filled. No attachment URL beyond the board's
  official preview-document link was exposed in the board rows.
- Planning feed: one Padrenda-specific Xunta record, one page; DOG publication
  date 2021-04-21, official notice and ZIP links retained in
  `evidence/proyectos.jsonl`.
- Preserved source pages: `evidence/padrenda-board.html` and
  `evidence/xunta-planning.html`; runner output and state are
  `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Coverage limitation: the public board does not expose a historic archive or
  pagination link; no claim is made about notices no longer exposed by the
  current board. The separate BOP is not omitted as an incomplete municipal
  board, because it is a general provincial publication. No login or write
  operation was used.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_padrenda`: 2 tests passed, including a non-urbanism
  notice with original metadata and a two-page Wicket pagination fixture.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to
  `evidence/`: status `ok`, five rows, zero clicks, not truncated.
- Live `PadrendaAyuntamientoAdapter.backfill_proyectos`: status `ok`, one
  source-backed planning record, no fabricated coordinates.
