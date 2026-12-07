# Coreses — research notes

## Official notice sources

- Main and only verified municipal notice board: [Sede Electrónica de Coreses — tablón](https://coreses.sedelectronica.es/board/).
- Municipal mirror/host: none separately verified. The official Diputación de Zamora municipality page links to this same Coreses sede; it does not expose a distinct mirror or archive: [Diputación de Zamora — Coreses](https://www.diputaciondezamora.es/opencms/diputacion/detalle-informacion/Coreses/).
- The board is an EsPublico Gestiona board (`*.sedelectronica.es`), so the shared reader is configured with `anuncios.enabled: true` and the official `/board/` URL. The reader reads the complete visible listing and preserves each source document link, title, expediente, procedure, category, description, and explicitly documented publication date. There are no keyword, category, or date filters.
- The board page presents a search box, but no public archive list or prior-pages archive was exposed in the verified response. Gestiona’s public board represents notices currently on display; this capture therefore covers all four records returned by the complete listing, not withdrawn historical notices.
- The provincial BOP and any independent procurement feed are not part of this capture. Individual municipal notices that cite a BOP remain included when they appear on Coreses’ own board.

## Planning / project source

- The [Castile and León PLAU planning archive](https://servicios.jcyl.es/PlanPublica/default_plau.do) is the official regional archive and is useful for consulting Coreses planning instruments. I did not verify a stable, machine-readable municipal feed of current projects or planning proceedings there or on the municipal site, so `proyectos.enabled: false`. This is a project-feed coverage limitation, separate from the complete notice-board capture.
- `licencias.enabled: false` because no reliable public municipal licence register was verified. `schedule.enabled: false`; no schedule feed was verified.

## Live capture and evidence

Live read performed 2026-12-06 using `municipio.anuncios_runner.update` with the loaded manifest’s `_output_dir` set to `evidence/`.

- Feed: `https://coreses.sedelectronica.es/board/` (HTTP 200).
- Pages visited: 1 initial board page; Gestiona reported no further page control. Reader clicks: 0. No failed pages, loops, or caps; state `complete: true`, `truncated: false`.
- Captured: 4 notices, all marked `clase: pendiente` for later classification. All expose the source category `Anuncios`; procedures are `Procedimiento Genérico`, `Quejas y Sugerencias`, `Concesión de Subvenciones`, and `Licencias Urbanísticas`.
- Explicit publication dates: 2026-11-16, 2026-11-06, 2026-09-28, and 2026-08-18. Each record includes its source document URL, title, expediente, procedure, category, description, and publication date. No end dates were exposed.
- Examples confirm non-urbanism coverage: the 2026-11-16 Judge of Peace notice, the 2026-11-06 water/sanitation fee ordinance notice, and the 2026-09-28 birth/adoption aid bases.
- Preserved evidence: `evidence/coreses-board-first-page.html`, `evidence/anuncios.jsonl`, and `evidence/anuncios_state.json`.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_coreses` passes (2 tests), including a non-urbanism notice and a multi-page reader fixture.
