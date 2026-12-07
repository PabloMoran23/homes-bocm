# Segura de la Sierra — INE 23081

## Official sources

- [Municipal electronic notice board](https://seguradelasierra.sedelectronica.es/board) — public Gestiona board; the town homepage labels it “Tablón Anuncios / Bandos institucionales”. The shared `municipio.gestiona_board.read_board` reader reads the whole current list using the Wicket “Mostrar más” request.
- [Municipal “Avisos y bandos” archive](https://seguradelasierra.org/category/avisos-y-bandos/) — official municipal website category, linked under “Avisos / Info de utilidad”. It exposes 22 archive pages and older public notices. The adapter parses every page and merges duplicate items with the Gestiona list while retaining the second source URL.
- [Planning and urbanism transparency index](https://seguradelasierra.sedelectronica.es/transparency/36d632e6-9554-45e6-ac74-55c0d67d17c1/) — public municipal inventory of planning document groups. It lists DSU Segura de la Sierra 1979 (6 documents), DSU Cortijos Nuevos 2000 (3), Núcleos Rurales 2007 (27), Adaptación LOUA DSU Segura de la Sierra y Cortijos Nuevos 2021 (32), and POU Cortijos Nuevos 2025 (27). These groups are preserved in normal project output with `publication_ready: false`; the index does not expose dates of approval or geometry in the accessible listing.
- The site links to the [BOP Jaén](https://bop.dipujaen.es/) and procurement services. The general provincial gazette and separate procurement feed are not municipal boards, so they are not included. Individual municipal notices surfaced on the town's own lists are included.

## Live capture

Read-only live capture completed on 2026-12-06 through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to `evidence/`.

- Gestiona board: 18 notices, 1 “Mostrar más” request, 2 board responses, complete. Document IDs provide stable source identities. All 18 include a publication date, expediente, procedure, category and description; dates range from 2023-07-28 to 2026-12-04.
- Municipal archive: 22 archive pages visited (21 next-page links), 217 listed entries. One same-date notice was also present on Gestiona and merged with its additional municipal post URL, leaving 216 archive-only entries. The archive index entries include a title, explicit publication date, category, excerpt and individual post URL; dates range from 2022-06-20 to 2026-11-23. The index cards do not expose expediente, procedure or document attachment links.
- Union: 234 unique output notices, 22 pagination requests total, `truncated: false`, `complete: true`. Original categories are preserved: 216 “Avisos y bandos”, 10 “Ayudas y Subvenciones”, 3 “Anuncios”, 2 “Bandos”, 2 “Órganos de gobierno” and 1 “Ordenanzas y reglamentos”. All records remain pending classification.
- Capture evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The planning inventory output is `evidence/proyectos.jsonl`.

The Gestiona board exposed only its current public list; no separate historical archive control was visible there. The municipality's separate 22-page “Avisos y bandos” archive supplies the exposed older list. No general BOP Jaén issues were treated as a municipal mirror. The archive adapter preserves each article URL; it does not fetch the full body behind every archive card, so descriptions there are the listing excerpt when present.

## Coverage limits and configuration

- The planning inventory is a document-group index rather than a project register. The five source titles and document counts are emitted as inventory records; dates, coordinates, geometries and individual nested document rows are not invented. Geometry is unavailable and `publication_ready` is false.
- No reliable public register of granted licences was verified; `licencias.enabled` is false. Scheduled ingestion is disabled. `geocode.jitter_missing` is false.
- Manifest identity: code `23081`, province Jaén, autonomous community `andalucia`. Notice capture is enabled on the official board URL and combines the shared Gestiona reader with the supplementary municipal archive reader.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_segura_de_la_sierra` — 3 tests passed, including a non-urbanism notice, multi-page Gestiona parsing, archive pagination parsing and planning inventory metadata.
- Live notice runner result: `status: ok`, 234 notices, `truncated: false`.
- Live planning inventory extraction: 5 named groups; output is explicitly not publication-ready because no project geometry is supplied.
