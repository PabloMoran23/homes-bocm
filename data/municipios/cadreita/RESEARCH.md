# Cadreita: official notice capture research

## Sources verified

- [Official Gestiona notice board](https://cadreita.sedelectronica.es/board/): public read-only GET returned HTTP 200 on 2026-12-06. The page has the Gestiona announcement table and headers, but the live table contained only its empty-row template. The shared `municipio.gestiona_board.read_board` reader confirmed 0 announcements, 0 pagination clicks, and `truncated=false`. This is a verified empty current board, not an access denial.
- [Municipal “Anuncios Oficiales” archive](https://cadreita.es/actualidad/anuncios-oficiales/): official municipal WordPress list with public pagination. Pages 1 through 9 were followed (the root URL and `/page/2/` through `/page/9/`); the final page had no next link. The adapter fetched all 82 linked notice detail pages. It keeps entries as published on the municipal page, including its 7 items marked `NOTICIAS`, and does not apply subject or date filters.
- The site links to the board from its [official municipal announcements page](https://cadreita.es/actualidad/anuncios-oficiales/). The general [Boletín Oficial de Navarra](https://bon.navarra.es/) and the separate procurement service are not treated as municipal notice feeds.

## Live capture and evidence

Command run with the requested Python environment and `MunicipioManifest._output_dir` set to `evidence/`:

```python
from pathlib import Path
from municipio.manifest import load_manifest
from municipio.anuncios_runner import update
m = load_manifest("cadreita")
m._output_dir = Path("evidence").resolve()
update(m)
```

Result: 82 records, 8 pagination advances in the archive, `truncated=false`, all 82 marked `clase: pendiente`. The records are the deduplicated union of the current board and municipal archive; the current board contributed no rows. The live files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. Raw source snapshots are in `evidence/source_pages/`: `board-live.html`, 9 archive page HTML files, and 82 notice detail HTML files.

Available source metadata in the 82 archive records:

- Titles and absolute source URLs: 82 each.
- Original categories: 82 (`ANUNCIOS OFICIALES`: 75; `NOTICIAS`: 7).
- Explicit publication dates: 75, normalized to ISO `YYYY-MM-DD`; range `2021-01-26` to `2025-03-24`. Seven archive items had no parseable publication date and retain a null date.
- Descriptions: 77; linked attachments: 42.
- Expediente and procedure: neither field is exposed in the inspected archive pages/details.

## Coverage and planning

The municipal archive is fully paginated and supplied the historical records above. The live Gestiona board is currently empty, so this batch is **blocked for current-board coverage** despite the usable archive capture. The archived site is not evidence that the present board has no current notices beyond the live read performed on 2026-12-06. Recheck the board on a later capture.

Cadreita has a [municipal “Aprobación provisional Plan Urbanístico Municipal” publication](https://cadreita.es/aprobacion-provisional-plan-urbanistico-municipal/) dated 2021-08-12, but it is a single historical publication rather than a maintained planning inventory/feed. No reliable current planning feed was verified, so `proyectos.enabled=false`. Licences and schedule are disabled; no coordinates are generated.

## Parser verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cadreita` passes 4 tests. Tests cover two-page archive pagination, a non-urbanism employment notice, stable IDs, documented Spanish month dates, attachment extraction, and the union contract with Gestiona rows.
