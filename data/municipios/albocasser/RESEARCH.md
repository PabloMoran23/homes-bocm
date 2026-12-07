# Albocàsser municipal sources

## Notice capture

- Official municipal notice board: https://albocasser.sedelectronica.es/board/
- Official electronic office: https://albocasser.sedelectronica.es/
- The board is a Gestiona `sedelectronica.es` board. `anuncios.enabled: true` and `anuncios.board_url` select the shared `municipio.gestiona_board` reader, which follows the Wicket “Mostrar más” pagination and captures every visible notice without topic/date filters.
- The municipal website https://www.albocasser.es/ links to the electronic office. No separate municipal mirror or dedicated municipal issue archive hosted by Diputación was found during source discovery. The general BOP de Castellón (https://bop.dipcas.es/PortalBOP/informacion/) is a province-wide gazette, not a dedicated Albocàsser archive, so it is outside this municipal capture. The separate state procurement profile is likewise outside scope.

## Planning and other feeds

- No reliable, structured municipal planning feed or complete public planning record was verified. `proyectos.enabled` is therefore false. Urbanism notices published on the official board remain included in the all-subject notice capture.
- `licencias.enabled` and `schedule.enabled` are false because no complete public feed for either was verified. Missing geocodes are not jittered.

## Live capture record

Captured with `municipio.anuncios_runner.update` on 2026-12-06 using the job evidence directory.

- Result: 12 notices, 1 “Mostrar más” request after the first page (2 pages visited), `truncated: false`, `complete: true`.
- All 12 rows had an official document URL, title, explicit publication date, expediente, procedure, original category, and description. No end dates were exposed.
- Explicit publication dates ranged from 2026-01-07 through 2026-12-04 (seven distinct dates).
- Source categories: `Anuncios` (5) and `Ayudas y Subvenciones` (7). No subject filtering was applied.
- The board page exposed the current paginated list and no separate archive or historical listing link. This capture represents the full list exposed by the board at capture time; the source does not establish a historic archive beyond that list.
