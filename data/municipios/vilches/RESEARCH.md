# Vilches: notice board and coverage research

## Official sources checked

- [Official electronic notice board](https://vilches.sedelectronica.es/board/): the municipality's Gestiona board. The capture uses the shared `municipio.gestiona_board` reader, which reads every rendered row and follows the board's `Mostrar más` pagination when present.
- [Official transparency portal](https://vilches.sedelectronica.es/transparency): a categorized transparency document index (including employment, urbanism, subsidies, and contracting). It is not presented as an archive or mirror of the notice board, so its documents are not added as board notices.
- The [Jaén Provincial Gazette](https://bop.dipujaen.es/) publishes provincial-wide issues and is not a dedicated Vilches board or issue archive. It is outside this municipal capture. The [Andalusian Gazette notice on historical Vilches planning](https://www.juntadeandalucia.es/boja/2017/106/29) is a publication record, not a current municipal planning feed.

The official site currently links to the notice board and transparency portal. The board page exposed no archive control or historical-issues list during this capture. Its visible rows are the active notices. No separate official municipal mirror or archive was found in the board's exposed links. The main municipal website host `www.vilches.es` refused the read-only request during research; no additional official notice list was discoverable there. This does not block the working official board capture.

## Live capture

Ran `municipio.anuncios_runner.update` with the Vilches manifest and `manifest._output_dir = evidence/` on 2026-12-07. The reader visited the single board listing page and followed 0 pagination requests. It returned 14 notices, `truncated: false`; `evidence/anuncios_state.json` records `complete: true`. `evidence/anuncios.jsonl` preserves the capture.

- Categories as published: Anuncios (10), Ayudas y Subvenciones (2), Empleo Público (2).
- Source procedures are present on all 14 notices: Certificados o Informes (2), Información y Promoción Turística (1), Subvenciones Solicitadas a Otra Administración (3), Declaraciones Responsables o Comunicaciones (2), Selecciones de Personal y Provisiones de Puestos (3), Agendas de Actividades (2), Procedimiento Genérico (1).
- All 14 rows have an explicit publication date. Observed dates range from 2025-01-17 through 2026-11-26; no end dates were supplied. Expediente is available on all 14, description on all 14 (13 distinct descriptions), and each row links to its official preview document. Captures retain source category and procedure and are marked pending classification by the shared pipeline.
- The board returned notices across categories, including employment; no subject, category, or date filtering was applied.

No complete public municipal project/planeamiento inventory or reliable current project feed was verified. The Junta's official gazette confirms historical planning acts but does not expose a current municipal project feed in the pages checked. Accordingly, `proyectos.enabled` is false. `licencias.enabled` and `schedule.enabled` are false; missing-coordinate jitter is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vilches` passes. Tests cover a non-urbanism employment notice and a two-page response with a stable union of notices.
