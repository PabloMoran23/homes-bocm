# Sástago — INE 50240

## Official notice sources

- [Sástago electronic headquarters, official notice board](https://sastago.sedelectronica.es/board/) — public Gestiona board; its exposed list is the primary official municipal notice source. The root [headquarters landing page](https://sastago.sedelectronica.es/info.0) links this board and shows recent board entries. The production manifest uses the shared Gestiona reader and fixes `anuncios.enabled: true` and this exact `anuncios.board_url`.
- [Municipal website “Tablón de Anuncios”](https://sastago.es/ayuntamiento/tablon-de-anuncios/) — its visible content is municipal news/event posts rather than a second formal notice register; direct read returned HTTP 403 (nginx). It was not treated as an official notice-board mirror. The accessible sede remains the official electronic board. No authentication or access-control bypass was attempted.
- The sede exposes the current board list, with a Wicket “Mostrar más” control when further rows exist. No separate historic notice archive or archive pagination link was exposed in the public board response. The separate “Archivo” item on the sede is a procedure/service catalog category, not a public notice archive.

The general [Boletín Oficial de la Provincia de Zaragoza](https://bop.dpz.es/) and independent procurement services are useful discovery links for related publications, but are not included as feeds: the general BOP and independent procurement service are outside this municipal capture. The sede already republishes individual BOP documents on its own board when placed there.

## Live capture and coverage

Live run: `municipio.anuncios_runner.update` with the Sástago manifest and `manifest._output_dir` set to the workspace `evidence/` directory. Result: `status=ok`, 12 notices, 0 “Mostrar más” clicks, `truncated=false` / state `complete=true`. One board page was visited; the official page did not expose a next-page control. All 12 exposed rows were kept without subject/category/date filters. The result included 8 original-category `Anuncios`, 2 `Presupuesto`, 1 `Órganos de gobierno`, and 1 `Empleo Público` notice.

All 12 records have a document URL, title, explicit publication date, expediente, procedure and description. No record exposes an end date. Publication dates range from 2024-12-27 to 2026-12-02 (11 distinct dates). IDs retain the shared reader's stable Gestiona identity. The output is stored at `evidence/anuncios.jsonl`; capture state is `evidence/anuncios_state.json`.

Coverage is the complete public list exposed by the official electronic board at capture time. The municipal website’s news page returned 403 but did not present a separate formal notice archive in its publicly indexed content. The general BOPZ is intentionally not called a missing municipal feed. The live capture contained notices, so the adapter is operational.

## Planning, licences and schedules

The municipal planning catalog was checked on the headquarters, but no reliable public planning feed with named, verifiable project records was found. `proyectos.enabled` is therefore false. `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false. No dates or coordinates were inferred.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sastago` — 2 tests passed. Tests cover a non-urbanism employment notice and multi-page reader behavior with deduplication.
- Live shared-reader capture via `municipio.anuncios_runner.update` — 12 rows, complete, no pagination clicks required.
