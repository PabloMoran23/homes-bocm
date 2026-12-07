# Pedro Martínez (INE 18152) — source research

Capture reviewed on 2026-12-06 using anonymous, read-only HTTP requests.

## Notice feeds captured

- **Official electronic notice board (Gestiona):** <https://pedromartinez.sedelectronica.es/board/>. The board is publicly readable and contains 11 notices across two rendered result pages (initial page plus one “Mostrar más” AJAX response). All 11 were captured; the shared `municipio.gestiona_board.read_board` reader reported one click and `truncated=false`. Publication dates explicitly shown by the board span **2025-01-28–2026-11-30**. Original categories: `Anuncios` (8), `Empleo Público` (2), and `Presupuesto` (1). Original procedures: `Procedimiento Genérico` (5), `Elecciones` (3), `Subvenciones Solicitadas a Otra Administración` (2), and `Elaboración y Aprobación del Presupuesto` (1). The reader retained board expediente numbers, descriptions, preview-document URLs, categories and procedures.
- **Municipal website announcement archive:** <https://pedromartinez.es/participacion/anuncios/>. The public listing currently exposes 9 detail pages on a single page and no next-page link. All 9 listing items and their public detail pages were captured. Their explicitly displayed dates span **2023-02-13–2026-01-23**. Listing entries include environmental information, electoral notices, jury lists, ordinances, local information/news, and an employment call. No topic filtering was applied. Ten attachment links were found across the detail pages (including municipal PDFs and a linked BOP document). The page has no exposed archive pagination; older items not shown there cannot be verified from this feed.
- The two feeds were combined with stable source-specific IDs. Current union: **20 notices** (11 board + 9 archive); no exact duplicates across the sources were found. Capture completed with `truncated=false`. New rows are marked `clase: pendiente` by the shared pipeline.

Evidence is preserved under the job evidence directory: `pedromartinez_gestiona_board_initial.html`, `pedromartinez_gestiona_board_ajax_1.xml`, `pedromartinez_archive_page_1.html`, nine `pedromartinez_archive_detail_1_*.html` pages, `anuncios.jsonl`, and `anuncios_state.json`. The Gestiona initial page and all archive listing/detail pages were readable; the shared reader also completed its AJAX page request.

## Planning and related municipal feeds

The municipal website links a **Plan de ordenación urbana** page at <https://pedromartinez.es/ayuntamiento/plan-de-ordenacion-urbana/>. It currently provides generic explanatory text about a POU rather than a verified local plan inventory, publication feed, or individual planning instruments. No reliable municipal planning feed was verified, so `proyectos.enabled` is false and no project records are emitted. Licences and a municipal schedule are also disabled because no public feed for them was verified; missing coordinates are not jittered.

The municipal website also links **Ordenanzas** at <https://pedromartinez.es/ayuntamiento/ordenanzas/> and a **Perfil del contratante** at <https://pedromartinez.es/ayuntamiento/perfil-del-contratante/>. These are useful reference pages but are separate from the dedicated announcements listing; the announcements capture itself remains unfiltered. The general **Boletín Oficial de la Provincia de Granada** (<https://bop.dipgra.es/>) is a provincial gazette, not a dedicated Pedro Martínez issue archive, and is outside this municipal capture. Independent procurement services are likewise outside scope.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pedro_martinez` passed (3 tests). Tests cover a non-urbanism notice, two-page archive traversal and merge with the shared board, and preservation of board rows. The live run used `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`; it returned `status=ok`, `rows=20`, `clicks=1`, and `truncated=false`.
