# Tiana — INE 08282

## Official notices

The municipality links its official notice board from the [Ajuntament's
administrative information page](https://tiana.cat/ajuntament/informacio-administrativa/)
and the [seu-e.cat municipal portal](https://seu-e.cat/ca/web/tiana). Both resolve
to the same [Tiana Gestiona board](https://tiana.eadministracio.cat/board/). The
board identifies the view as `Tots` (all) and exposes a Wicket `Veure'n més`
control. The shared `municipio.gestiona_board` reader follows that control and
preserves each record's document preview URL, title, expediente, procedure,
original category, description, and publication date where shown.

The live read on 2026-12-07 returned 34 notices over the initial view and three
additional Wicket requests (four page segments total). The reader reported
`truncated: false`; the board's more-results control disappeared, and all 34
records were written with `clase: pendiente`. Documented publication dates span
2022-01-17 through 2026-11-30. Available original metadata includes procedure,
category, description, expediente, title/document label and publication date;
the displayed list did not expose a distinct end date. Preview URLs are the
available official attachment/document links. Records without an explicit date
remain undated.

No separate public archive or additional municipal notice-board host was linked
from the municipal site or the seat portal. The board itself exposes older
records through its paginator. The general [BOPB](https://bop.diba.cat/) and the
separate [Catalan public procurement profile](https://contractaciopublica.cat/)
are useful related sources, but they are not dedicated municipal-board mirrors
and are outside this notice capture. Urban-planning, employment, subsidies,
tax, personnel and other notices remain together in the unfiltered board.

## Planning feed

The official [Tiana urbanism page](https://tiana.cat/serveis/urbanisme/) links to
the [AMB Geoportal planning-expedient listings](https://geoportalplanejament.amb.cat/Informacio/Contingut/Llistats_expedients/Llistats_expedients_ca.htm)
and the [Catalan planning register](https://dtes.gencat.cat/rpucportal/#/consulta/cerca).
The AMB index has municipality code 08282 and exposes the general urban-planning
inventory PDF (`b`) plus the subset with no mapped scope (`c`). The adapter reads
both municipal inventories, deduplicates by official expediente number, and
omits only records explicitly marked historical. This keeps the project output
separate from notices while retaining the source's expediente status and dates.

The live planning inventory produced 96 non-historical records from the two
PDFs: 81 from list `b` (9 PDF pages) and 15 from list `c` (2 PDF pages), with no
duplicate expediente IDs. Approval dates are explicitly shown for all 96 and
span 1959-10-05 to 2024-10-31; publication dates are shown for 77 and span
1970-03-03 to 2024-11-27. The PDFs state an inventory update date of
2025-01-01. The inventory includes status codes `V`, `V/A`, `G` and `N G`, which
are preserved in `estado_expediente`/`fase`; the PDF legend explains them. No
project-level geometry is provided, so coordinates remain null and records have
`publication_ready: false`.

## Evidence and coverage

- Notice snapshot and state: `evidence/anuncios.jsonl` and
  `evidence/anuncios_state.json` (34 rows, complete, three pagination requests).
- Planning snapshot: `evidence/proyectos.jsonl` (96 rows; source PDFs updated
  2025-01-01).
- The board capture was complete for the public view served at capture time.
  The AMB planning inventory is a dated snapshot and may lag later planning
  actions; notices for newer actions are still captured by the municipal board.
- No reliable public register of granted building/activity licences was
  verified. Licences and scheduled polling are disabled; missing coordinates
  are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_tiana`
passes the deterministic notice-field, non-urbanism-notice, Wicket pagination,
and planning-inventory parser tests. The live notice capture ran through
`municipio.anuncios_runner.update` with the manifest output directory set to the
local `evidence/` folder.
