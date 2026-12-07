# Cervera del Río Alhama — INE 26047

## Official announcement sources

- **Municipal electronic board:** https://cerveradelrioalhama.sedelectronica.es/board/ — HTTP 200 on 2026-12-06. It is the municipality's Gestiona board and is configured for the shared `municipio.gestiona_board` reader. The response contained two active rows, both with document preview URLs. The reader visited the initial board page and followed zero AJAX “Mostrar más” links; it returned 2 notices with `truncated=false` (complete for the exposed current list).
- **Electronic office home:** https://cerveradelrioalhama.sedelectronica.es/ — the official site's home/index and public search result expose the municipal board module. No distinct archive or additional public notice list was found in the accessible board page or its links. The direct `/info.0` route redirected in a loop during the local check; `/board/` remained accessible and populated.
- **Municipal website:** https://aytocerveradelrioalhama.larioja.org/ — HTTP 200. Its “Sede electrónica” link points to the board above. The separate public Plenos archive at https://aytocerveradelrioalhama.larioja.org/ayuntamiento/plenos has records organized by year, but is a meeting-minutes archive, not a public notice board, so it is not treated as an additional notice feed.

The live board capture on 2026-12-06 returned:

| Title | Publication date | Procedure | Source category | File / expediente | Document URL |
| --- | --- | --- | --- | --- | --- |
| 9.- ANUNCIO EXPOSICIÓN PÚBLICA EXPDT MODIFICACIÓN DE CRÉDITOS Nº 10-2026 | 2026-12-03 | Modificaciones Presupuestarias | Presupuesto | 792/2026 | https://cerveradelrioalhama.sedelectronica.es/preview-document/5e5f0518-f940-4267-a9cd-40c40dcc850e |
| 3.- Bando de Alcaldía-Presidencia | 2026-11-19 | Juzgado de Paz | Bandos | 838/2026 | https://cerveradelrioalhama.sedelectronica.es/preview-document/98b88ffa-15ee-4266-83fb-76d7918b5cf1 |

The board descriptions are retained in the JSONL capture. The notices span municipal finance and a non-urbanism judicial appointment. The reader leaves classification as `pendiente` and retains original procedures and categories. Source dates are normalized to ISO format; no end dates or attachment links were separately exposed in the board row.

## Capture and coverage

`municipio.anuncios_runner.update` was run with `manifest._output_dir` set to the supplied `evidence/` directory. Result: `status=ok`, 2 rows, 0 pagination clicks, complete state. Evidence files are `evidence/source-board.html`, `evidence/anuncios.jsonl`, and `evidence/anuncios_state.json`. IDs are the shared reader's stable IDs derived from the Gestiona host and document UUID.

No dedicated municipal mirror hosted by the Diputación was found. The general Boletín Oficial de La Rioja and the independent national procurement profile are separate feeds, not hosted municipal boards, and are outside this notice capture. For reference, the BOR is https://web.larioja.org/bor-portada and the procurement profile is linked from the e-office; neither is represented as a missing municipal board. The current public board exposes only active notices and did not expose a historical archive. Accordingly, the capture covers the complete list currently exposed by `/board/`, not historical notices no longer displayed there.

## Planning and licences

The Government of La Rioja describes its SIU at https://www.larioja.org/territorio/es/ordenacion-territorio-urbanismo/siu-sistema-informacion-urbanistica as a viewer of current municipal plans, modifications and developments. The Cervera viewer at https://siu.larioja.org/mapa_municipio.php?cod_ine=047 displays a Plan General Municipal, named plan modifications and plans of development. However, the local public read-only request to both the specific viewer and `https://siu.larioja.org/` returned HTTP 403, so no response suitable for a deterministic adapter or source evidence could be captured. The viewer itself states that its information has no legal validity and that definitive municipal approvals should be consulted at the corresponding town halls. The official municipal site did not expose a separate accessible planning register. `proyectos.enabled` therefore remains false pending an accessible authoritative record source; the SIU links are included here for follow-up.

No public register of granted building or activity licences was verified. Application forms are not treated as a licence feed. `licencias.enabled` and `schedule.enabled` remain false, and `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cervera_del_rio_alhama`: 2 tests passed.
- Tests retain a non-urbanism notice and exercise a two-page AJAX board response through the shared reader, including all rows and complete pagination state.
