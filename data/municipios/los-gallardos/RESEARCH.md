# Los Gallardos: official publication sources

## Sources and capture

- Current municipal notice board: <https://sede.losgallardos.es/board/>. This is the official esPublico Gestiona board linked from the municipality's current electronic sede. The manifest enables announcements and points to this exact URL; the adapter delegates current-board pagination and parsing to `municipio.gestiona_board.read_board`.
- Previous municipal board / archive: <https://www.losgallardos.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad_rol.xsp?p=Gallardos>. The current sede exposes this as “Enlace al Tablón de Anuncios (Antes del 20/09/2026)”. Direct anonymous access returned a JavaScript human-verification challenge (“Please enable JavaScript… visitante humano”), so historical entries could not be enumerated. The adapter marks captures truncated while that archive is inaccessible, preserving the current records.
- Useful legacy portal reference: <https://www.losgallardos.es/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=Gallardos>. This also returned a human-verification challenge. It is the Diputación-hosted municipal portal, not the general BOP. The general provincial gazette is not included because it is not a dedicated municipal board.
- Current sede landing page: <https://sede.losgallardos.es/info.0>. Its public menu links to the current board and confirms the pre-migration archive link.

## Live capture result

A live run of `municipio.anuncios_runner.update` wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` using the requested evidence output directory. It captured 8 current notices from the current Gestiona board, with 0 “Mostrar más” clicks; the live board currently exposes one page. The runner state is `complete: false` because the official legacy archive could not be read, not because of a subject filter or a provincial/procurement feed omission. IDs use the shared stable Gestiona identity based on sede host and document UUID.

The published fields available on the live page were document title, official preview URL, expediente, procedimiento, original categoría, description and publication date. All 8 rows have those fields. Publication dates range from 2026-11-23 to 2026-11-30. The current capture includes election act notices, a plenary-session call and an assembly notice; these are all retained without category or keyword filtering. No end dates or attachment links were exposed in the board rows. The runner records all rows as pending classification.

Tests use an in-memory two-page Gestiona response, including a non-urbanism employment notice, and verify stable IDs. They do not depend on network access.

## Planning, licences and schedule

No reliable, dedicated official planning/project feed was verified from the accessible municipal sources. The broad notice board is captured as announcements and is not promoted into a planning inventory. Therefore `proyectos.enabled` is false. No public register of granted licences was verified; `licencias.enabled` and `schedule.enabled` are false. Missing coordinates are not jittered.
