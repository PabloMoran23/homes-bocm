# Miguel Esteban — INE 45101

## Official sources reviewed

- [Official Gestiona notice board](https://miguelesteban.sedelectronica.es/board/) — live HTTP 200 on 2026-12-07. The shared Gestiona reader followed the public “Mostrar más” request and captured 17 active notices from 2 board pages.
- [Municipal Anuncios archive](https://miguelesteban.es/informacion-de-relevancia-juridica/anuncios.html) — live HTTP 200. This is the town website's dedicated official Anuncios category and archive. The adapter followed all 9 exposed pages (`start=0` through the final page), capturing 27 distinct archive entries. Archive cards have article links and, when exposed, summaries and documents. The cards do not document a full publication year; no dates were inferred from crawl time or image paths.
- [JCCM urbanism decisions archive](https://urbanismo.castillalamancha.es/acuerdos-expedientes) — official planning decisions index. A full scan followed its 228 pages and identified 4 Miguel Esteban planning documents, written separately to `proyectos.jsonl`. The records carry the date displayed in the index, the official document URL, and no fabricated geometry. No verifiable coordinates or geometry are published in these records.
- The general [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) and separate procurement feeds were not treated as this municipality's notice board. Their existence does not make the dedicated municipal capture incomplete.

## Capture and metadata

The live `municipio.anuncios_runner.update` run wrote to the local `evidence/` directory on 2026-12-07. It returned `status=ok`, `truncated=false`, `complete=true`, and 44 pending-classification notices: 17 from Gestiona and 27 from the municipal archive. It visited 2 Gestiona pages (one AJAX continuation) and all 9 archive pages. Stable source-specific IDs are retained; exact-title matches are merged only across sources, while distinct notices with repeated generic titles remain separate.

Across the 44 notices, 43 retain the source category `Anuncios` and one `Bandos`. All 44 have a description; 19 expose attachment links. The 17 Gestiona records have source-provided publication dates, expediente and procedure values. Documented ISO publication dates are `2025-01-22`, `2025-12-18`, `2026-10-15`, `2026-11-06`, `2026-11-13`, `2026-11-17`, `2026-11-23`, `2026-12-02`, `2026-12-03`, and `2026-12-04`. No end dates were present. Archive dates without a source year are left empty.

The planning scan found four dated documents:

- [Definitive approval of Modification No. 3 of the NNSS](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/CPOTU%20Toledo%20Aprobaci%C3%B3n%20definitiva%20Modificaci%C3%B3n%20Puntual%20N%C2%BA%203%20de%20%20las%20NNSS%20de%20Miguel%20Esteban.pdf) — 2025-09-25.
- [Technical urbanism commission record, Toledo](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/cci_toledo_modificacion_puntual_no_3_nnss_de_miguel_esteban.pdf) — 2024-03-01.
- [Urbanism file 008/15/PL](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/expte_008_15_pl_miguel_esteban.pdf) — 2019-05-16.
- [Certificate of agreement for NNSS Modification No. 2](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/5_certificado_acuerdo_mp_2_nnss_miguel_esteban_to.pdf) — 2019-04-11.

## Validation and limits

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_miguel_esteban` — 2 tests passed, including a non-urbanism notice and multi-page archive parsing/deduplication.
- Live announcement evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` (`rows=44`, `clicks=9`, `complete=true`). Planning output evidence: `evidence/proyectos.jsonl` (`rows=4`, 228 index pages scanned, `publication_ready=false`).
- The announcement capture covers the active board and the entire exposed municipal Anuncios archive. The archive is not a historical archive of removed active-board notices; it is the official article archive presently exposed by the municipality. The planning documents have no verified spatial geometry, so their geometry fields remain null and publication readiness is false. No public municipal granted-licence register was verified; licences and schedule are disabled.
