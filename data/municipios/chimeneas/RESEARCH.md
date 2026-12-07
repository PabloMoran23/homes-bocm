# Chimeneas: municipal sources and capture

## Official sources checked

- [Official electronic notice board](https://chimeneas.sedelectronica.es/board/) — Gestiona. The shared `municipio.gestiona_board.read_board` reader reads the whole active list, including its Wicket “Mostrar más” pages. The live read on 2026-12-06 returned 8 distinct records; there was no more-results control, so it made 0 pagination clicks and reported `truncated: false`.
- [Electronic-sede home](https://chimeneas.sedelectronica.es/info.0) — shows a short “Tablón de anuncios” recent-items teaser, not an archive. Its notices are represented in the active board list.
- [Municipal notice-board landing page](https://www.chimeneas.es/ayuntamiento/tablon-de-anuncios/) — states that the official notice board is inside the electronic sede and links to it. Its notice section exposes two announcement cards.
- [Municipal announcements archive](https://www.chimeneas.es/participacion/anuncios/) — the two exposed records are the 2026-11-23 Juez de Paz call and the 2026-04-29 first-bimester rubbish-tax collection notice. Their detail pages were opened. The Juez de Paz attachment matches records on Gestiona and is deduplicated; the older tax notice is no longer on the active board, so it is included from the municipal archive as a ninth record. No archive pagination or further archive links were exposed.
- [Municipal urban-planning page](https://www.chimeneas.es/ayuntamiento/plan-de-ordenacion-urbana/) — a verified planning-document inventory, with [NN.SS.-Chimeneas](https://www.chimeneas.es/export/sites/Chimeneas/.galleries/Plan-de-Ordenacion-Urbana-Documentos/NN.SS.-Chimeneas.pdf) and [Adaptación a la LOUA de las NN.SS.](https://www.chimeneas.es/export/sites/Chimeneas/.galleries/Plan-de-Ordenacion-Urbana-Documentos/Adaptacion-a-las-LOUA-de-las-NN.SS.-Chimeneas.pdf). The adapter emits both documents as ordinary project inventory records; the source gives no publication date or project geometry.

The general [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) and separate procurement services were not captured because they are not dedicated Chimeneas municipal boards or archives. The municipal landing page points users to the board for its official notices.

## Live announcement capture

`municipio.anuncios_runner.update` was run with the Chimeneas manifest and `_output_dir` set to `evidence/`. It returned `status=ok`, 9 rows, 0 Gestiona pagination clicks, and `truncated=false`. All records are left `pendiente` for later classification. Source dates are preserved as ISO dates; the active-board range is 2026-09-21 through 2026-12-02 and the one archived municipal-only record is dated 2026-04-29.

The active board preserves the source title, preview-document URL, publication date, expediente, category, procedure, and description where supplied. Its original categories include `Anuncios`, `Presupuesto`, `Bandos`, and `Ayudas y Subvenciones`; original procedures include `Padrón Fiscal`, `Modificaciones Presupuestarias`, `Juzgado de Paz`, `Procedimiento Genérico`, `Elecciones`, and `Subvenciones Solicitadas a Otra Administración`. The archived municipal page gives the 2026-04-29 date, title, source article URL, and PDF attachment links, but no category or procedure.

Preserved source pages and generated capture output are in `evidence/`: `board.html`, `sede-home.html`, `municipal-notice-mirror.html`, `municipal-notice-archive.html`, the two municipal announcement detail pages, `planning-inventory.html`, `anuncios.jsonl`, and `anuncios_state.json`. The planning output is `proyectos.jsonl`.

## Coverage and validation

The current active Gestiona board and all announcement pages exposed by the municipal archive were read successfully. The municipal site's announcement archive is a two-item exposed list, not a paginated historical archive; only those two entries can be verified there. The additional historical entry is included, and the duplicate Juez de Paz announcement is not counted twice. The capture does not include unrelated general provincial-gazette or procurement feeds.

Planning coverage is the two official documents currently exposed by the municipal inventory; no dated planning case feed or geometry-bearing project feed was found. Licences and schedule capture are disabled. `geocode.jitter_missing` is false.

Validation: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_chimeneas` passes all 3 tests, covering official planning links, a non-urbanism notice, multi-page Gestiona pagination, and archived-notice deduplication/capture.
