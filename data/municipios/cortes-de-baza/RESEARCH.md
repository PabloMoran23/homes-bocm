# Cortes de Baza — source research

## Municipal notices

The official [municipal e-office](https://sedecortesdebaza.dipgra.es/opencms/system/modules/sede/elements/secciones/index) links its “Tablón de anuncios” to the Diputación de Granada hosted G·TABLÓN for Cortes de Baza. The board identifier is `TA053`; this is the dedicated municipal notice board, even though its host is the Diputación:

- [G·TABLÓN — T.A. de Cortes de Baza](https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=TA053)
- [Official municipal e-office](https://sedecortesdebaza.dipgra.es/)

The board initially renders an empty-looking list. Selecting “Mostrar búsqueda avanzada” and searching with “¿Mostrar históricos?” enabled exposes the archive. The adapter leaves number, title, description, publication dates, and announcement type filters blank; it does not select by subject or date. The result pager exposed seven pages. On 2026-12-06, the live `municipio.anuncios_runner.update` capture visited the initial board, the advanced-search panel, the unfiltered historical search, and pages 2–7. It captured 63 notices, with `truncated: false` and `complete: true`.

The capture had 63/63 explicit publication dates and 63/63 end dates. The publication-date range was 2021-12-09 through 2026-10-29. Every captured row includes its original notice number, title, and the source description text. The list view does not expose a file/expediente, procedure, or separate original category field. It shows a “Descargar Documento” form action, but not a stable direct attachment URL; the adapter preserves the public board URL and announcement number instead of fabricating a document link. New rows remain `pendiente` for later classification.

## Related official sources and coverage limits

The [municipal P.T. transparency board](https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=PT053) is a separate transparency repository, not a notice-board feed. Its public search requires a criterion and does not provide an unfiltered enumeration route, so it is not included as though it were a complete notice list. It may host source documents for individual municipal publications. For example, the [BOP Granada issue of 2026-04-14](https://bop.dipgra.es/export/sites/bop/.galleries/Documentos-BOPs-en-PDF/bop-14_04_2026-b6088a0c-3720-11f1-995e-506b8df30cc0-1776121388925.pdf) includes the municipal approval of the Plan Local de Instalaciones y Equipamientos Deportivos and points to the P.T. page for its full text. The general BOP is a separate provincial gazette and is outside this municipal capture; the P.T. page remains a useful related link.

The e-office exposes Urbanismo as a trámite category but no verifiable public register or archive of planning instruments or planning proceedings. Therefore `proyectos.enabled` is false until a reliable municipal planning feed is verified. No public register of granted licences was verified, so `licencias.enabled` is false. `schedule.enabled` is false and missing geocodes are not jittered.

## Capture evidence

The live capture outputs and saved public response pages are under the job's `evidence/` directory: `anuncios.jsonl`, `anuncios_state.json`, `source_start.html`, eight AJAX response pages (advanced search, query, and six further result pages), and `source_trace.json`. The saved evidence is a read-only public capture; no external site was modified.
