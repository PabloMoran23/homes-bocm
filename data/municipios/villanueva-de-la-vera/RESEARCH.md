# Villanueva de la Vera: official publication sources

## Municipal notices

- Official electronic sede and notice board: [https://villanuevadelavera.sedelectronica.es/board/](https://villanuevadelavera.sedelectronica.es/board/)
- The board is Gestiona. Capture uses the shared `municipio.gestiona_board.read_board` reader, which follows the Wicket **Mostrar más** requests and keeps all listed categories.
- Live capture performed on `2026-12-06` through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to `evidence/`. Result: 11 notices, 1 pagination request, `truncated: false`, `complete: true`. The initial board plus the one Wicket continuation on the same official host were visited. Capture evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Captured publication dates range from `2025-01-09` to `2026-12-04`. Every row includes the stable Gestiona document ID, preview URL, title, expediente, procedure, original category, description, and publication date where supplied by the board. The board did not expose a closing date or separate attachment URLs in the captured listing; the document preview URL is retained for each notice.
- Categories in the captured board: `Anuncios` (8), `Ordenanzas y reglamentos` (2), and `Ayudas y Subvenciones` (1). Procedures: `Procedimiento Genérico` (5), `Subvenciones Solicitadas a Otra Administración` (4), `Intervención y Control Interno` (1), and `Aprobación o Modificación de Ordenanza Fiscal Reguladora` (1). This includes employment and other non-urbanism announcements; no subject filters are applied.
- The board currently exposes its active list and the paginated continuation. No separate official municipal archive or dedicated Villanueva de la Vera issue archive was verified. The general [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) and [Diario Oficial de Extremadura](https://doe.juntaex.es/) publish notices from many authorities; they are not included as feeds because they are general gazettes, not dedicated municipal boards or municipal issue archives. They may be useful for locating formal notices.

## Planning and other project coverage

- The municipal [website](https://www.villanuevadelavera.es/) and official sede were checked for a separate, reliable public planning inventory. No such inventory was verified. Urban-planning notices that appear on the municipal board are captured as part of the full notice list, but the board is not treated as a distinct project inventory.
- `proyectos.enabled` is therefore `false`; `licencias.enabled` is `false` because no reliable public municipal licence register was verified. `schedule.enabled` is `false` and `geocode.jitter_missing` is `false`.

## Verification

- Parser/adapter tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villanueva_de_la_vera` (3 tests passed).
- Live board capture completed without a reader error or truncation.
