# Pilas: notice and planning sources

## Municipal notices

- **Official board:** [https://pilas.sedelectronica.es/board/](https://pilas.sedelectronica.es/board/), the Pilas e-office Gestiona board.
- **Municipal mirror/link:** the Ayuntamiento website links “Tablón de Anuncios” to [https://www.pilas.es/es/actualidad/tablon-de-anuncios](https://www.pilas.es/es/actualidad/tablon-de-anuncios); it redirects to the same official board, so it is not a second feed.
- The board is an active-exposure list. Its “Mostrar más” Wicket action paginates it; `?page=N` is not a valid paging method. The shared `municipio.gestiona_board.read_board` reader retains session cookies and follows this action. Capture has no topic or date filters.
- Public municipal capture on 2026-12-07 returned **19 notices over the initial page and one additional page** (one “Mostrar más” click), complete with no failed pages or cap. Captured original categories: Anuncios (11), Presupuesto (4), Empleo Público (3), Ayudas y Subvenciones (1). Original procedures and expediente references are included where exposed. All 19 rows carried a publication date, from **2025-01-09** through **2026-12-04**; no end date was exposed. Dates were normalized from the board's displayed dates. Records retain title, official preview-document URL, publication date, category, procedure, description and expediente where supplied; document download/attachment links are not separately exposed in the board rows.
- Live evidence: `evidence/anuncios.jsonl` (19 rows) and `evidence/anuncios_state.json` (`complete: true`, one click). This capture is of current notices; the board does not expose a public archive control in the verified view. The municipal website describes its **old e-office** as consultation-only for procedures before 2019-10-16 ([official e-office information](https://www.pilas.es/es/sede-electronica/)); no distinct legacy notice archive/list was verified, so it is not represented as a second notice feed.
- The BOP de Sevilla and the independent procurement profile are useful external references, but they are not included as feeds: the BOP is a general provincial gazette, and procurement has a separate service. Their omission does not make the municipal board capture incomplete.

## Planning and other outputs

No reliable public municipal planning feed was verified, so `proyectos.enabled` is false. The municipal homepage links to “PGOM y Consultas públicas”, but no stable public inventory of planning publications was verified for this adapter. No public licence register was verified (`licencias.enabled: false`). Scheduling is disabled. Missing-coordinate jitter is disabled.

## Verification

- `python -m unittest municipio.test_pilas` using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`: 2 tests passed, including a non-urbanism notice and multi-page pagination.
- Live capture used `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`: status `ok`, 19 rows, one click, `truncated: false`.
