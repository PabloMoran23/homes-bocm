# O Rosal: municipal sources and capture

## Official sources

- [Official municipal notice board](https://orosal.sedelectronica.es/board/) (Gestiona). The sede's [information page](https://orosal.sedelectronica.es/info.0) exposes “Taboleiro de anuncios”, municipal ordinances, the PEP O Calvario and the Plan Xeral de Ordenación Municipal (PXOM). The board is the official universal notice list. It is read without subject, category or date filters, and includes public records beyond urbanism, such as employment, public activities and river conservation.
- [Municipal website](https://orosal.gal/) is a publication and news site, not a second comprehensive notice register. Current official municipal news items link back to the sede board and transparency portal for official bases. No separate public archived board or dedicated municipal gazette was verified.
- The [BOPPO](https://www.boppo.depo.gal/) is the general provincial gazette. It is outside this municipal capture; documents cross-published there are not treated as a distinct municipal source. The notice board itself includes municipal notices and links to the relevant source documents.
- Planning: the sede's [municipal regulations page](https://orosal.sedelectronica.es/info.0) links the PXOM and PEP O Calvario, but no reliable, structured feed of planning cases/publications was verified. Therefore `proyectos.enabled: false`; this means the normal project output is intentionally unavailable, while the documents linked from the sede remain useful planning references. No licensing register was verified either.

## Capture

Live read performed through `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`. The shared Gestiona reader visited `https://orosal.sedelectronica.es/board/` and followed one “Mostrar máis” AJAX pagination request (2 list pages total). It returned 16 unique notices, `truncated: false`, `complete: true`; raw output and state are preserved as `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The live set has 12 notices in source category `Anuncios` and 4 in `Emprego Público`. Each row includes a stable Gestiona document ID, preview-document URL, title, expediente, procedure, source category and description when exposed. Publication dates are explicitly present on all 16 rows, from 2025-01-22 through 2026-12-01; no end dates were exposed. The source also exposes future dated content when present; no date cutoff is applied. These counts describe the live board on the capture date and will change as the board changes.

Coverage: the public current board was readable and its pagination ended normally. No evidence of an offered public archive was found; historically removed notices therefore are not covered. The separate provincial gazette and procurement profile are not part of this municipal board capture.

Validation: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_o_rosal` passes (2 tests), including a non-urbanism notice and two-page pagination.
