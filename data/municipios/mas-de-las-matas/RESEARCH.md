# Mas de las Matas — research and capture

## Official announcement sources

- Municipal electronic office and its live notices: <https://masdelasmatas.sedelectronica.es/board/>.
- Official office home, which links to the same board and shows the latest items: <https://masdelasmatas.sedelectronica.es/info.0>.
- The board is Gestiona (`*.sedelectronica.es`). The shared `municipio.gestiona_board` reader is configured through `anuncios.enabled: true` and the official `anuncios.board_url`; it follows the session-bound “Más publicaciones” request and retains all board rows without topic, category, or date filters.
- Review of the board and its navigation found no separate public archive/list or historical-board link. The reader exposed one page of records plus one “Más publicaciones” request. Board completeness here means all records exposed by the official board at capture time; the site did not offer a separate archive in the pages checked.
- The sede home links to the municipal procurement profile and transparency portal. These are separate services, and no separate dedicated municipal notice-board mirror or issue archive was verified there. They are not folded into the board capture. The general [Boletín Oficial de la Provincia de Teruel](https://236ws.dpteruel.es/) is a useful independent publication source, but is outside this municipal-board capture.

## Live capture

Ran with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, calling `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory.

- Source URL: <https://masdelasmatas.sedelectronica.es/board/>.
- Fetches: initial board page plus one “Más publicaciones” AJAX continuation (2 page responses total, `clicks: 1`).
- Captured: 10 unique notices; reader reported `truncated: false`, and output state is `complete: true`.
- Evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Explicit publication dates parsed from the official table: 2025-12-19 through 2026-12-04. End dates were not populated in the captured rows.
- Available source metadata is retained per row: document URL/ID, title or source-provided “Anuncio.xsig”, publication date, expediente, procedure, original category, and description where supplied. The capture includes entries from Padrón Municipal de Habitantes, Ordenanzas y reglamentos, Certificados o Informes Urbanísticos, Subvenciones Solicitadas a Otra Administración, and Procedimiento Genérico. All 10 records are left pending classification by the shared pipeline.
- Coverage limits: the capture is the complete public exposure returned by the official board during this read. No historical archive was linked from the board navigation. No reliable municipal planning feed was found; `proyectos.enabled: false`. Licences and schedule are disabled, and missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mas_de_las_matas` passes. Tests cover a non-urbanism employment notice and multi-page pagination/deduplication.
