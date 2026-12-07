# Monda — INE 29073

## Official notice sources

- [Official electronic notice board](https://monda.sedelectronica.es/board/) —
  official Monda Gestiona board (`*.sedelectronica.es`). It exposes a complete
  table with document, expediente, procedure, category, description and publication
  date columns, plus document preview links. The first page has a **Mostrar más**
  control. The shared `municipio.gestiona_board` reader follows its session-bound
  AJAX pagination without topic or date filters.
- [Electronic office home](https://monda.sedelectronica.es/info.0) links to the
  notice board and shows a short selection of notices. It is not a separate archive
  or list; the full board is the capture source.
- The board's municipal surface contains active/exposed notices, including a
  2025-dated item still displayed. No distinct public archive or expired-notice
  list was exposed from the reviewed board. The capture is complete for the board
  the office exposes at capture time; it does not claim historic notices removed
  from that board.
- The [Boletín Oficial de la Provincia de Málaga](https://www.bopmalaga.es/) is a
  general provincial gazette, not a dedicated Monda board/archive, and is not
  ingested. Some board items reference BOP in their titles; their municipal board
  records are retained. The separate public procurement service is also outside
  this municipal board capture.

## Live capture

Captured 2026-12-06 using
`municipio.anuncios_runner.update` with `manifest._output_dir` set to this job's
`evidence/` directory. The reader made two successful board requests: the initial
`/board/` page and one `Mostrar más` AJAX request. It returned **10 notices** with
`truncated: false` (`anuncios_state.json` says `complete: true`). No keyword,
category or date filter was applied. All records retain a stable Gestiona source
ID, municipal source host, official document preview URL, title, expediente,
procedure, original category, description and explicit publication date where
the board supplied those values. No end dates or attachment links were shown in
the captured rows. New records have `clase: pendiente`.

Publication dates present (ISO 8601):

- 2026-11-27: 3 notices
- 2026-11-19: 2 notices
- 2026-11-18: 1 notice
- 2026-11-17: 1 notice
- 2026-11-16: 1 notice
- 2026-11-09: 1 notice
- 2025-01-01: 1 notice

Original category counts: `Empleo Público` 5, `Anuncios` 5. This is only a
description of this capture, not a parser filter. The live JSONL and state file in
`evidence/` are the preserved capture evidence.

## Planning and licences

The official site exposes urban-planning application procedures and static
planning-document references, but no verified, maintained public inventory/feed
of municipal planning projects or their geometry was found. Consequently
`proyectos.enabled` is false; notices about planning that are published on the
official board remain in the all-category announcement capture. No licences
granted register was verified, so `licencias.enabled` is false. Schedule execution
is disabled and missing geocodes are not jittered.

## Validation and coverage

- `python -m unittest municipio.test_monda`: 2 tests passed. Tests cover a
  non-urbanism notice with source metadata and a two-page union across categories
  using the shared Gestiona reader.
- Live local `anuncios_runner.update`: `status=ok`, 10 rows, one AJAX click,
  `truncated=false`.
- No separate public historical archive was found; therefore past notices no
  longer exposed by the board are not represented. The general BOP and separate
  procurement site are intentionally outside this municipal capture scope.
