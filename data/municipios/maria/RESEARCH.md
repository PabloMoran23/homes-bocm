# María (Almería): source research

## Official notice sources

- Current municipal electronic board (Gestiona): <https://sede.maria.es/board/>. The board contains eight notices in the live capture and exposes its rows without authentication. The shared `municipio.gestiona_board.read_board` reader handles its “Mostrar más” pagination; the captured board had no additional page.
- Sede landing page: <https://sede.maria.es/info.0>. It links the current board and the historical board described as announcements before 30 June 2026.
- Dedicated municipal board on the Diputación de Almería municipal website: <https://www.maria.es/Servicios/Tablon/Tablon.nsf/VporEntidadCategoria?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Maria>. Its expanded view is specific to `Ayuntamiento de Maria`, and includes all topics. The Dipalme documentation explains that active notices move to a separate archived database after their publication period: <https://www.dipalme.org/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=5B4D5ACCE8847FA4C1256CEC002F04FB&p=dipalme>.
- Historical board linked by María’s sede: <https://www.maria.es/Servicios/cmsdipro/index.nsf/tablon_view_categoria123.xsp?p=Maria>.
- Dedicated municipal archived-notices view: <https://www.maria.es/Servicios/Tablon/tablonarchivado.nsf/VporEntidadCategoria/?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Maria>.

The adapter unions the live Gestiona board with the Dipalme municipal view and tries both official historic views. It retains all source categories and does not filter by subject or date. Each legacy notice includes its public detail URL; available publication date, category path, description, expediente and attachments are copied from that detail page. Legacy document IDs derive from the stable 32-character source document key. Gestiona IDs come from the shared reader.

The municipal site also links the Ayuntamiento’s profiles on the Plataforma de Contratación del Sector Público: <https://contrataciondelestado.es/>. That independent procurement service is outside this municipal-board capture. The general BOP de Almería is also a separate provincial gazette and is not included. Useful municipal links are the <https://www.maria.es/Servicios/cmsdipro/index.nsf/index.xsp?p=Maria> and the <https://www.maria.es/Servicios/cmsdipro/index.nsf/portal_transparencia.xsp?codigo=Ayuntamientos+2019&p=Maria>.

## Live capture

Capture ran through `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory, on 2026-12-06. The request visited four board pages/entry points: the Gestiona board; the active Dipalme view; and the two historic-view URLs above. The two historic endpoints returned a human-verification challenge (HTTP 200 challenge page, with “What code is in the image?” / human visitor prompt), so neither could be read by public, read-only requests. The runner correctly marks `complete: false`; historic notices are a known coverage gap.

| Feed | Pages / attempts | Captured notices | Publication dates | Other available metadata |
| --- | ---: | ---: | --- | --- |
| Gestiona current board | 1 | 8 | 8/8; 2026-11-04 through 2026-12-03 | 8 titles, expedientes, original categories, procedures and descriptions; no attachments exposed in the board rows |
| Dipalme municipal active view | 1 | 421 | 156/421; 2015-11-09 through 2026-12-05 | 421 original category paths; 373 descriptions; 388 attachment sets; 7 expedientes |
| Dipalme historic views | 2 attempted; access denied by verification challenge | 0 | unavailable | Archive coverage is incomplete |
| **Union written to `evidence/anuncios.jsonl`** | **4** | **429** | **164/429; 2015-11-09 through 2026-12-05** | **429 unique IDs and absolute source URLs; all remain pending classification** |

The active Dipalme listing exposed no further `Next` link in this capture. All 421 listed details were readable. A blank date means the source detail page did not document a publication date; it is not inferred. `evidence/anuncios_state.json` records 429 rows, four page/entry attempts and `complete: false`.

## Projects and other outputs

No reliable, dedicated municipal planning feed or structured project inventory was verified. Planning-related notices published to either board are captured as ordinary notices. Accordingly `proyectos.enabled: false`; `licencias.enabled: false`, `schedule.enabled: false`, and `geocode.jitter_missing: false`.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_maria` passes 3 deterministic tests. Tests cover a non-urbanism employment notice, stable IDs, explicit dates, attachment links, and two-page pagination with deduplication.
