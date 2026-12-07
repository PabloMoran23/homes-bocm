# Macastre (46158): source research

## Municipal notices

- Official municipal notice board: [Tablón de anuncios de la Sede Electrónica de Macastre](https://macastre.sedelectronica.es/board/).
- The official sede home [lists the same board](https://macastre.sedelectronica.es/info.0) and its current entries. The board is Gestiona, so capture uses `municipio.gestiona_board` with `anuncios.enabled: true`; no municipality-specific parser is needed.
- No separate municipal notice-board mirror or public expired-notice archive was linked from the board or sede home during this review. The board exposes notices currently in exposure. The public page has a “Mostrar más” pager; the live read exhausted it. Historical issues in the general [Boletín Oficial de la Provincia de Valencia](https://bop.dival.es/) are a separate provincial gazette, not a dedicated Macastre archive, and are outside this capture. The Ayuntamiento's BOP publications linked by the notices remain accessible through each official notice's preview/document link.
- Do not infer completeness beyond the exposed board: this capture is complete for the board's live list, but does not reconstruct expired notices that are no longer exposed. No separately linked archive was discoverable.

## Live capture and evidence

On 2026-12-06, `municipio.anuncios_runner.update` was run with the manifest output directory set to `evidence/`. It called the shared Gestiona reader against the official board:

- Pages visited: 2 (initial board HTML plus one session-bound “Mostrar más” AJAX response).
- Notices captured: 12, deduplicated by the shared reader's stable source/document identifiers.
- Pagination clicks: 1; `truncated: false`; `anuncios_state.json` reports `complete: true` for the exposed board.
- Original categories: Ordenanzas y reglamentos (3), Anuncios (2), Presupuesto (3), Empleo Público (2), Ayudas y Subvenciones (2). All 12 were retained, including employment, budget, grants, regulations and general notices.
- Publication dates explicitly shown: 9 distinct dates, from 2024-12-26 through 2026-10-05; all 12 rows had a publication date. Publication/expiry metadata is retained only when supplied by the board. The available rows also expose title, expediente, procedure, category, description, and official preview-document URL; no separate attachment links or expiry dates were exposed in the board rows.
- Source evidence: `evidence/source_pages/page-1.html`, `page-2.xml`, and `manifest.json`; normalized live capture: `evidence/anuncios.jsonl` and `anuncios_state.json`.

## Planning and licences

- The official sede home lists a [Solicitud de Información Urbanística](https://macastre.sedelectronica.es/info.0) and an Urbanismo y Vivienda trámite category. These are service/application routes, not a public inventory or reliable feed of planning instruments or municipal projects. Searches of the official municipal and sede domains did not reveal a separate published planning inventory. Therefore `proyectos.enabled: false`; there is no verified planning feed to put in the normal project output.
- No public register of granted licences was verified; application forms do not establish granted permits. `licencias.enabled: false`.
- No municipal event schedule was verified; `schedule.enabled: false`. Missing coordinates remain unset and `geocode.jitter_missing: false`.

## Coverage limits

The live board read succeeded and returned notices. Coverage is limited to the currently exposed municipal board and does not include unrelated BOP issues or independent procurement feeds. Expired board entries cannot be recovered from the sources exposed by the sede. If the municipality later publishes an archive or a dedicated planning inventory, reassess these settings.
