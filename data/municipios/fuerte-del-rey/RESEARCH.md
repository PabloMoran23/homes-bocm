# Fuerte del Rey — 23035

Verified live on 2026-12-06. The public municipal notice board returned 18
notices; all were captured and the board reader reached its end without a
pagination gap. Records remain pending classification.

## Official sources checked

- [Municipal website](https://www.fuertedelrey.es/) — HTTP 200. Its home page
  links “Tablón de Edictos” directly to the municipal seat, establishing the
  seat as the municipality's official board.
- [Official electronic seat home](https://fuertedelrey.sedelectronica.es/info.0)
  — HTTP 200, Gestiona / esPublico.
- [Official notice board](https://fuertedelrey.sedelectronica.es/board/) — HTTP
  200. The shared Gestiona reader followed the “Mostrar más” Wicket request
  once. It returned 18 unique documents and reported `truncated: false`.
- [Official transparency portal](https://fuertedelrey.sedelectronica.es/transparency)
  — HTTP 200. It exposes transparency categories and counts, including 11
  normative documents, but is a transparency document repository rather than a
  second notice list. Its urbanism category reports 0. It is not merged into
  the notice capture.
- [Official normative information page](https://fuertedelrey.sedelectronica.es/normative)
  — HTTP 200, general legal-information page; no dated notice or municipal
  publication archive was exposed there.
- [BOP Jaén](https://bop.dipujaen.es/) is the general provincial gazette. It is
  useful for municipal resolutions also published provincially, but is outside
  this municipal-board capture. The seat board itself contains a notice titled
  “BOP- Anuncio de aprobación definitiva reglamento de funcionamiento y uso del
  vivero de empresas”. No separate Fuerte del Rey gazette or dedicated BOP
  archive was found.
- The seat also links a [contractor profile](https://fuertedelrey.sedelectronica.es/contractor-profile-list).
  It is a separate procurement service, not a municipal notice board, so it is
  not included.

## Capture and metadata

The manifest enables announcements and points to the exact official board URL.
It uses `municipio.gestiona_board.read_board` via the shared runner. The live
`municipio.anuncios_runner.update` run wrote its evidence to the requested
`evidence/` directory: 18 rows, 1 “Mostrar más” click, `complete: true`,
`truncated: false`. [The raw initial board page](../../../evidence/board_initial.html)
and [captured JSONL](../../../evidence/anuncios.jsonl) are preserved there;
the corresponding state is [anuncios_state.json](../../../evidence/anuncios_state.json).

All 18 records have an explicit publication date, source document ID, preview
URL, expediente and procedure. Available publication dates range from
2026-02-10 through 2026-12-03. The original source category is retained: 17
records are in “Anuncios” and one in “Órganos de gobierno”. Procedures include
personnel selection, grants, plenary meetings, budget modifications, budget
settlement, tax register, e-administration and normative provisions. Original
description text is retained. The stable Gestiona document preview URL is the
record URL. The preview page offers “Descargar una copia” through a session
query link; the board does not expose a durable attachment URL in its row, so
no attachment URL is synthesized. The board does not present a distinct
historical-archive link; the 18 returned public rows are the complete list
exposed by its current paginated view.

## Planning and licences

No reliable public planning feed was verified: the official transparency
portal reports 0 records under “Urbanismo, obras públicas y medio ambiente”,
and the municipal website/seat checks exposed no public planning project
inventory. Accordingly, `proyectos.enabled` is false and no project data is
claimed. No reliable public licence register was found; `licencias.enabled` is
false. Scheduling is disabled and missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fuerte_del_rey`
  — 1 test passed. The fixture exercises the shared parser over two pages,
  asserts the non-urbanism plenary notice and preserved source metadata, and
  confirms pagination completes without truncation.
- Live shared-runner capture — `status: ok`, 18 rows, 1 click,
  `truncated: false`.
