# A Fonsagrada (INE 27018)

## Official announcement sources

- Primary municipal notice board: https://concelloafonsagrada.sedelectronica.es/board/
- Official electronic headquarters homepage and board link: https://concelloafonsagrada.sedelectronica.es/info.0
- The board is an esPublico Gestiona `/board/` instance. It exposes a “Máis publicacións” Wicket control; `municipio.gestiona_board.read_board` follows that control with its session cookie. The manifest enables announcements and pins the official board URL, so this capture uses the shared reader and preserves every exposed record without a subject or date filter.
- The homepage and board expose the same notice list. No separate municipal archive or dedicated municipal board mirror was found in the official pages checked. The public BOP de Lugo is a general provincial gazette, not a dedicated A Fonsagrada board/archive, and is outside this municipal capture. Independent procurement feeds are also outside scope.

## Live announcement capture

On 2026-12-06, `municipio.anuncios_runner.update` ran with `manifest._output_dir` set to `evidence/`. It completed successfully: 63 notices, 3 “Máis publicacións” requests after the initial board page (4 pages/responses visited in total), `truncated: false`, and `complete: true`. No loop, failed page or reader cap was reported. Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The capture contains 63 unique Gestiona IDs and 63 preview-document URLs. The exposed records have publication dates from 2010-09-23 through 2026-12-02; all 63 have a publication date, and none exposes an end date. All 63 have a source category and procedure. Original categories are preserved: Anuncios (52), Ordenanzas e regulamentos (8), Emprego Público (1), Orzamento (1), and Axudas e Subvencións (1). Procedure values are present on all rows, with “Outros” on 57. Expediente and description fields are present on all rows as returned by the reader; 57 expediente values are the portal's generic “Os meus Documentos” label. The individual records retain their official title, category, procedure, description, expediente, publication date, source URL and document UUID. Captures remain pending classification.

This completion claim is limited to the full public list exposed by the board during the live read. No older closed-notice archive was linked from the board/homepage during this check, so the 63 rows should not be read as a claim about notices that the portal has already removed from its public list. There were no inaccessible pages in this capture.

## Planning output

- SIOTUGA municipal planning status/inventory: https://siotuga.xunta.gal/siotuga/urb?lang=es_ES
- A Fonsagrada inventory link from the official row: https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27018
- The electronic headquarters homepage also links its “Inventario municipal no visor SIOTUGA” to SIOTUGA. The official Xunta page lists INE 27018, “Plan general de ordenación municipal”, definitive approval 2019-07-03, and “Planeamiento general adaptado a la LSG”. The adapter preserves this as one current municipal planning record in `evidence/proyectos.jsonl`; it does not invent a project location or geometry. `publication_ready` is false because no geometry was obtained and linked to this record.

Licences and schedule are disabled. `geocode.jitter_missing` is false. No coordinates are supplied.
