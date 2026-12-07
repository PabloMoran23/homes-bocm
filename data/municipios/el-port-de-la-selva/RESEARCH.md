# El Port de la Selva — INE 17140

## Official sources

- Municipal home: https://www.elportdelaselva.cat/ca/
- Official municipal announcement board: https://elportdelaselva.eadministracio.cat/board/
  The municipal website links directly to this Gestiona board under “Tauler
  d'anuncis i edictes”. The board labels its listing “Mostrant: Tots” and offers
  continuation through Gestiona's “Mostrar més” control. No separate archive
  link or historical board was exposed on the reviewed board page. Public
  notices are captured without category, subject, or date filtering.
- Official municipal planning page:
  https://www.elportdelaselva.cat/ca/l-ajuntament/normativa-plans-i-programes/normativa-urbanistica/
  It directs users to the Catalan Urban Planning Register (RPUC):
  https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html
  This is a useful source for current planning regulations, but the municipal
  page exposes no structured, complete project feed. Consequently
  `proyectos.enabled` is false. Planning notices published on the municipal
  board remain in the announcement capture.
- General ordinances in process:
  https://www.elportdelaselva.cat/ca/l-ajuntament/normativa-plans-i-programes/ordenances-i-reglaments-generals-en-tramit/
  This curated page links to examples of board notices and provincial bulletin
  records; it is a useful navigation page, not an additional complete feed.
- The site also links the separate public procurement profile at
  https://contractaciopublica.cat/ . This independent procurement service is
  outside the municipal notice-board capture. The general BOP is likewise a
  separate feed and was not treated as a missing municipal board source.

## Live board capture

Verified 2026-12-06 with public read-only access. The shared `municipio.gestiona_board`
reader fetched `https://elportdelaselva.eadministracio.cat/board/` and followed
one Gestiona “Mostrar més” AJAX continuation: 2 list responses, 1 pagination
click. It returned 13 unique notices, `truncated: false`; the runner state says
`complete: true`. No login or access denial occurred. The page gave no separate
archive link during this review.

The 13 notices span publication dates 2026-10-23 through 2026-12-03. Original
board categories: Anuncis (6), Pressupost (3), Òrgans de govern (2), and
Urbanisme (2). Records retain the source title, absolute Gestiona preview URL,
document UUID, expediente, procedure, category, description, and publication
date when the board supplies them. The 2 urbanism notices concern the PA-20 La
Mora development; a related project document is also listed as its own notice.
The 11 non-urbanism notices include employment, budget, and municipal
government records. Notice dates without source evidence remain absent.

The live output and state are preserved in the requested evidence directory:
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. All 13 rows remain
pending classification for the shared pipeline. No filtering or editorial
classification is applied by this adapter.

## Configuration and validation

- `anuncios.enabled: true`; `anuncios.board_url` is the official municipal
  Gestiona board. The shared reader handles pagination and stable Gestiona IDs.
- `licencias.enabled: false`: no reliable public granted-licence register was
  verified. `schedule.enabled: false` and `geocode.jitter_missing: false`.
- Exact municipality metadata is `codigo_ine: '17140'`, province Girona, and
  community `catalunya`.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_el_port_de_la_selva` passed 2 tests. Tests cover a
  non-urbanism notice, preserved source metadata, stable document identity,
  pagination, and deduplication.
- `municipio.anuncios_runner.update` with `manifest._output_dir` set to the
  supplied `evidence/` directory returned `status: ok`, 13 rows, 1 click, and
  `truncated: false`.
