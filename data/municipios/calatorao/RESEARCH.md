# Calatorao municipal sources

## Notice capture

- Official municipal notice board: <https://calatorao.sedelectronica.es/board/>.
- Platform: Gestiona (`calatorao.sedelectronica.es`). The manifest enables announcements and pins the official board URL; `municipio.anuncios_runner.update` therefore uses the shared `municipio.gestiona_board.read_board` reader.
- The board's own navigation links to the board and the municipal transparency portal. The board response has a session-bound “Mostrar más” Wicket control rather than stable numbered page URLs. The live reader visited the initial board page and followed 3 AJAX pagination requests (4 listing batches total). It returned 61 unique notices and `truncated: false`.
- The listing exposes all categories without filtering. Captured original categories: Ordenanzas y reglamentos (42), Empleo Público (8), Anuncios (5), Presupuesto (3), Urbanismo (2), and Órganos de gobierno (1). Original procedures and descriptions are retained in each row.
- All 61 rows had a documented publication date and an expediente, procedure, category, and description. Dates span 2015-03-09 through 2026-11-27; the distinct observed dates are 2015-03-09, 2025-11-13, 2026-09-22, 2026-09-30, 2026-10-07, 2026-10-16, 2026-10-22, 2026-11-09, 2026-11-16, 2026-11-23, 2026-11-25, 2026-11-26, and 2026-11-27. Each row has an official absolute `preview-document` URL, which provides the source document and a download control. No explicit end dates were present in the parsed board fields.
- The 61 records in `evidence/anuncios.jsonl` are left `clase: pendiente`, as required for downstream classification. `evidence/anuncios_state.json` reports 61 rows and a complete capture.
- No separate archived board or dedicated municipal mirror was linked from the official board navigation. Older notices were available in the paginated board itself. The municipal transparency portal was reviewed at <https://calatorao.sedelectronica.es/transparency/>; its visible entry is an Urbanismo, Obras Públicas y Medio Ambiente transparency category, not a second notice-board archive. The general BOP Zaragoza is a separate provincial gazette and is not included in this municipal feed.

## Planning, licences, and other feeds

- The official municipal urbanism page is <https://www.calatorao.es/servicios-municipales/urbanismo/>. It links the transparency portal and the municipal norms page, <https://www.calatorao.es/tramites-y-gestiones/pgou/normas-urbanisticas/>, but does not expose a maintained inventory/feed of current planning projects or their proceedings. Therefore `proyectos.enabled` is false; no project coverage is claimed.
- No reliable public register of granted licences was verified; `licencias.enabled` is false.
- The official website's news and the general provincial BOP are useful discovery links, but neither was identified as a complete dedicated municipal notice-board mirror. Independent procurement feeds are also outside this municipal capture.

## Verification

- Deterministic parser/contract tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_calatorao` (2 tests passed).
- Live local capture: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python` invoking `municipio.anuncios_runner.update` with `manifest._output_dir` set to this workspace's `evidence/` directory. Result: `status=ok`, 61 rows, 3 pagination clicks, `truncated=false`.
