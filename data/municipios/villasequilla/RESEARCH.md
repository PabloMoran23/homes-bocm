# Villasequilla — INE 45197

## Official announcement sources

- [Gestiona municipal notice board](https://ayuntamientodevillasequilla.sedelectronica.es/board/): live HTTP 200 on 2026-12-06. It identifies itself as “Tablón de anuncios”, shows “Mostrando: Todos”, the announcement columns, and the explicit empty-state text “No se han encontrado elementos”. The shared Gestiona reader confirmed an empty table (0 records, 0 pagination clicks, complete for the current board view). This source is included in the union, with its empty state retained as evidence.
- [Ayuntamiento’s Bandomóvil page](https://www.villasequilla.com/267-2/) links to the [public Villasequilla Informa archive](https://www.bandomovil.com/villasequilla). That archive is therefore treated as the municipality’s dedicated public communications mirror. The reader captures every listed category and message, without subject or date filters, then follows each detail link for the complete text and attachments.
- The Bandomóvil first page yielded 12 distinct messages. All 12 have an explicit publication date (ISO range 2015-10-21 to 2026-10-23), title, category and description. Categories as published: `Info General` (10), `Cultura` (1), `Medio Ambiente` (1). Three detail pages expose attachment links. No expediente or separate procedure is published in those records. IDs use the stable Bandomóvil message number.
- The archive’s numbered pager advertises pages 1–3. The root page and `pag=1` return the same 12 cards, but `pag=2` and `pag=3` both return HTTP 200 with zero cards. Those responses expose still more numbered links, producing a growing empty-page loop. These pages are treated as a coverage gap, not as proof that the archive is complete. `BoardResult.truncated` and `anuncios_state.complete` therefore remain false/true respectively (`truncated: true`, `complete: false`).

## Other official sources considered

- The municipality’s main site links the Bandomóvil service and has general news and employment pages, but no separate municipal notice-board archive was identified there. The Bandomóvil messages are captured from its dedicated municipal archive.
- The [Toledo provincial gazette](https://bop.diputoledo.es/) is a general provincial publication, not a dedicated Villasequilla board or municipal issue archive, so it is outside this municipal capture. The municipal [contractor profile](https://ayuntamientodevillasequilla.sedelectronica.es/contractor-profile-list) is also a separate procurement service and is not included. Both may be useful for other research but are not omitted municipal-board feeds.
- The regional [Castilla-La Mancha urbanism information page](https://urbanismo.castillalamancha.es/planeamiento) and [instrumentos de planeamiento](https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal/instrumento-planeamiento-municipal) describe the regional document deposit and its limits; they do not expose a complete, queryable, reliably current Villasequilla project feed. The official [CROTU Acta 9/2025](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/ACTA%209%20CROTU%2028-11-25.pdf) discusses the municipal Normas Subsidiarias (definitive approval explicitly dated 1995-11-29) and a PERI for PAU 13, but is a meeting act for a single proceeding rather than a complete planning feed. No project rows are synthesized from it. `proyectos.enabled` is false; coverage of planning projects is not claimed. Licences and schedule are disabled, and missing geocodes are not jittered.

## Capture and evidence

Live capture ran through `municipio.anuncios_runner.update` with `manifest._output_dir` set to the supplied `evidence/` directory. Result: 12 rows, all `clase: pendiente`, 15 Bandomóvil page requests counted (first list, two advertised archive pages, and 12 detail pages), 0 Gestiona “Mostrar más” clicks, `truncated: true`. The 12 notices remain available despite the incomplete archive; the overall capture is reported **blocked** until the advertised empty pages are resolved or the official archive confirms its end.

`evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the runner output. `evidence/source_evidence.json` maps 18 saved raw source pages in `evidence/source_evidence/` to their public URLs and HTTP status: the official board, municipal Bandomóvil link page, archive pages, and all 12 captured detail pages. The snapshots include both empty advertised pages. No dates are inferred from crawl time.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villasequilla`: 2 tests passed. Tests cover a non-urbanism cultural notice, original category/date retention, detail enrichment, and multi-page archive traversal.
- Live announcement capture returned records but was partial, so this adapter is not marked ready.
