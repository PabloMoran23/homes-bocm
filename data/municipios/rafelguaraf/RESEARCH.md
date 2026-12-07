# Rafelguaraf: notice board and municipal feeds

## Official notice sources

- **Electronic office and municipal notice board:** [https://rafelguaraf.sedelectronica.es/](https://rafelguaraf.sedelectronica.es/) and [https://rafelguaraf.sedelectronica.es/board/](https://rafelguaraf.sedelectronica.es/board/). The board is the official Gestiona electronic notice board linked from the electronic office as “Tauler d'anuncis”. The adapter is configured to use the shared `municipio.gestiona_board` reader, which captures every exposed row without category or subject filters.
- **Municipal public landing page:** [https://rafelguaraf.sedelectronica.es/info.0](https://rafelguaraf.sedelectronica.es/info.0). Its exposed link to the board confirms the board route. It also lists other electronic services; these are not additional notice boards.
- No separate municipal notice mirror or public notice archive was found in the official links or board page. The board capture therefore covers the current exposed board only. The shared Gestiona reader follows “Mostrar más” Wicket pages when offered and marks a failed or capped traversal as truncated.
- The general [Boletín Oficial de la Provincia de Valencia](https://bop.dival.es/) is a useful related publication source; it is not a dedicated Rafelguaraf mirror and is outside this municipal capture. BOP notices that the municipality also placed on its own board are included as board notices. The independent [state procurement platform](https://contrataciondelestado.es/) is likewise a separate feed and is outside scope.

## Live capture evidence

Ran `municipio.anuncios_runner.update` with the manifest output directory set to the workspace `evidence/` folder. Evidence files are `evidence/rafelguaraf-board.html`, `evidence/anuncios.jsonl`, and `evidence/anuncios_state.json`.

- Source visited: `https://rafelguaraf.sedelectronica.es/board/` (HTTP 200, no redirect).
- Pages visited: 1 initial page; 0 “Mostrar más” requests. The page exposed 9 rows and no further-page control.
- Result: 9 notices, `truncated: false`, `complete: true`; all are left `clase: pendiente` for the shared classification workflow.
- The nine explicit publication dates range from `2025-12-12` through `2026-11-27`; none of the captured rows lacked a publication date.
- Each row exposed a title, a unique Gestiona document UUID, preview-document URL, expediente, original category, original procedure, description, and publication date. No separate attachment URL was exposed in the board row; the preview-document URLs are retained as source links.
- Original categories: `Anuncis` (6), `Edictes` (1), `Ocupació pública` (1), `Ajudes i Subvencions` (1). Procedures span personnel selection, fiscal calendar, budget modification/approval, ordinance modification, and subsidy applications. For example, the capture includes a fiscal calendar notice as well as an employment notice; collection does not depend on urbanism subject matter.
- The board is a current-exposure list, not a demonstrated historical archive. Expired and removed notices cannot be claimed as covered. No additional dedicated official board or archive was found.

## Planning, licences, and schedules

No reliable official Rafelguaraf planning/project feed was verified, so `proyectos.enabled` is false. This means the normal planning/project output is intentionally unavailable; no coordinates, dates, or planning records have been inferred. Licences and schedules are disabled, and missing-coordinate jitter is false. The general BOP and separate procurement platform are not substitutes for a municipal planning feed.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_rafelguaraf` passes. Tests cover a non-urbanism notice and traversal across multiple mocked Wicket pages.
