# Quel — INE 26120

## Official notice sources

- [Quel electronic office](https://quel.sedelectronica.es/) — official municipal
  sede; the home URL redirects to `info.0`.
- [Electronic notice board](https://quel.sedelectronica.es/board/) — official
  Gestiona board, used as the primary and complete notice source. The shared
  Gestiona reader follows its “Mostrar más” session request and captures every
  exposed category, including non-urbanism matters.
- [Municipal website](https://quel.org/) and [Ayuntamiento page](https://quel.org/ayuntamiento/)
  — the site describes the municipal urbanism and works function, but provides
  no separate public project/planning register or dedicated notice archive in
  its site navigation. Therefore `proyectos.enabled` is false; urbanism notices
  published on the official board remain in the capture.

The general [Boletín Oficial de La Rioja](https://web.larioja.org/bor-portada)
is a useful related publication source, but it is a general provincial gazette,
not a dedicated municipal board or municipal issue archive, so it is not part
of this capture. Likewise no separate procurement service is included.

## Live capture

On 2026-12-06 the official board returned HTTP 200. The runner read the initial
board page and followed one Gestiona “Mostrar más” request (two board pages in
total, one pagination click). It returned 10 deduplicated notices and
`truncated: false`; the state records `complete: true`. Evidence is in
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

Captured source publication dates range from 2026-03-05 through 2026-12-04.
The board provides a title, publication date, expediente, original category,
procedure, description and official document-preview URL for the captured
rows. It did not provide an end date for these 10 records. Examples confirm
coverage beyond urbanism: an employment selection notice was captured with
category “Empleo Público” and procedure “Selecciones de Personal y Provisiones
de Puestos”; budget, municipal tax ordinance, public information, tax collection,
voter-count, campaign information and plenary notices were also present. The
published category and procedure strings are retained unchanged. IDs are
stable Gestiona source/document identifiers.

## Coverage and validation

- Captured all notices returned by the current official board, regardless of
  subject; public historical archive pages were not offered by the board.
- No reliable separate urban-planning feed was found; this is a planning-feed
  limitation, not a missing category in the notice capture.
- `licencias.enabled`, `schedule.enabled` and `geocode.jitter_missing` are
  false. No dates or coordinates are inferred.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_quel` passed (2 tests), including a non-urbanism
  notice and pagination across multiple pages.
- A live `municipio.anuncios_runner.update` with `manifest._output_dir` set to
  `evidence/` returned `status: ok`, 10 rows, one pagination click, and no
  truncation.
