# Albatàrrec — INE 25007

Verified on 2026-12-06. The public notice capture returned five notices and the
parser tests pass. Captured notices remain `pendiente` for later classification.

## Notice sources

- Official [Gestiona notice board](https://albatarrec.eadministracio.cat/board/)
  (primary source; HTTP 200). Used `municipio.gestiona_board.read_board`, the
  shared Wicket/session reader. One HTML listing page was visited; it contained
  five rows and no “Mostrar más”/next-page control (0 AJAX page requests).
  The local live capture is in `evidence/anuncios.jsonl` and
  `evidence/anuncios_state.json`; state says complete, 5 rows, 0 clicks.
- The rows contain stable Gestiona document UUIDs and absolute preview URLs,
  title, expediente, original procedure, original category, description, and
  publication date. Publication dates present: 2026-11-26, 2026-11-23,
  2026-11-13, 2026-02-11, and 2025-01-30. No end dates or separate attachment
  links were exposed in the board rows. The records include budget, ordinance,
  employment, and jury notices; nothing is filtered by topic.
- The official municipal [seu-e.cat portal](https://seu-e.cat/ca/web/albatarrec)
  links to a dedicated [Tauler d'edictes i anuncis page](https://seu-e.cat/ca/web/albatarrec/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis).
  Both pages were accessible during the local check. The dedicated page contains
  explanatory transparency text but no notice rows, archive, or list endpoint;
  therefore it contributes no second feed. Its link is retained here as a useful
  official reference. No public historical archive was offered on the Gestiona
  board page. The municipality's [job offers page](https://albatarrec.cat/ofertes-de-feina/)
  is a useful subject-specific reference, but it is not presented as the general
  official notice board and is outside this board capture.
- The general [Butlletí Oficial de la Província de Lleida](https://www.diputaciolleida.cat/serveis/butlleti-oficial-de-la-provincia/) is not included: it is a provincial gazette, not a dedicated municipal issue archive. The independent public procurement service is likewise outside this municipal-board capture.

## Planning and other coverage

- The municipal [online procedures page](https://albatarrec.cat/seu-electronica/tramits/)
  links to the Generalitat's [Registre de Planejament Urbanístic de Catalunya
  (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/).
  Generalitat material identifies the municipality's Normes Subsidiàries del
  planejament as file `2001/000438/L`. The adapter emits this single verified
  planning instrument, without invented dates or geometry; `publication_ready`
  remains false. Direct instrument documents should be reviewed before claiming
  parcel or project coverage.
- No reliable public register of granted licences was verified; licences are
  disabled. Schedules are disabled, and missing geocodes are not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_albatarrec` — 2 tests passed, including a non-urbanism notice and two-page Wicket-style pagination.
- Live `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`: status `ok`, 5 rows, 0 clicks, `truncated: false`.
