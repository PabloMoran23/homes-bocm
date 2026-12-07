# A Pastoriza (27044): official-source research

Research and live capture: 2026-12-06. Public, read-only requests only.

## Municipal notices

- Official municipal electronic notice board: <https://apastoriza.sedelectronica.gal/board/>.
- The official sede home identifies this service as “Tablón de anuncios”: <https://apastoriza.sedelectronica.gal/info.0>. The board uses esPublico Gestiona/Wicket pagination. The homepage teaser and the `/board/` list are the same municipal feed, so they are not treated as separate sources.
- The board's only exposed list is the current notice table with a “Mostrar más” control. No dated archive, historical search, or separate municipal gazette was linked from the inspected board/home content. The separate physical town-hall board is not exposed as a web feed.
- Capture used the shared `municipio.gestiona_board.read_board` reader through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to `evidence/`. It visited the initial board page and followed one Wicket “Mostrar más” request (2 pages total, 1 click). Result: 18 unique notices, `truncated=false`, `complete=true`; all 18 retained their published category, procedure, description, expediente, document URL, and publication date. There were 14 records categorized `Empleo Público` and 4 `Anuncios`; no category or date filters were applied. Publication dates range from 2024-12-27 to 2026-11-11. The source exposed no end dates. Notice links are absolute official `preview-document` URLs; the source does not expose a separate attachment list in the table.
- A live `info.0` fetch made during local verification returned a redirect loop in urllib. This did not prevent access to the direct board URL, which the official sede itself links as `/board`; the board capture completed without a gap. The homepage is only a discovery/teaser page, not another notice archive.

## Planning feed

- SIOTUGA, the Xunta de Galicia's official urban-planning inventory: <https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES>.
- The live inventory row identifies INE 27044 as “Plan xeral de ordenación municipal”, with the source approval date `2013-08-09` and status “Planeamento xeral adaptado á LOUG”. The municipal inventory entry is <https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27044>; the linked Xunta approval order is <https://siotuga.xunta.gal/siotuga/documentos/urbanismo/APASTORIZA/documents/27826no001.pdf>.
- The live planning capture wrote 1 project record to `evidence/proyectos.jsonl`. It records the explicit approval date only (`fecha_aprob`); publication date and geometry remain empty because the inventory does not establish them. The adapter verifies the municipal INE row on every update and fails if SIOTUGA stops exposing it.

## Coverage boundaries

- `anuncios` captures the complete currently exposed municipal electronic board and its pagination. No distinct public archive or dedicated municipal mirror hosted by the Deputación was found during source inspection.
- The general Boletín Oficial da Provincia de Lugo is a useful related source: <https://deputacionlugo.gal/gl/boletin-oficial-da-provincia-de-lugo>. It is a provincial gazette, not a dedicated municipal board or issue archive, so it is outside this municipal capture. Independent procurement/profile services are likewise outside the board capture. Their exclusion does not mean the municipal board is incomplete.
- No reliable public register of granted licences or municipal execution schedule was verified. Licences and schedule are disabled. `geocode.jitter_missing` is false; no coordinates are inferred.

## Verification artifacts

- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: live board capture and completeness state.
- `evidence/proyectos.jsonl`: live SIOTUGA planning record.
- `python -m unittest municipio.test_a_pastoriza`: 2 tests passed, including retention of an employment notice and pagination across two board pages.
