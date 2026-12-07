# La Parra (INE 06099)

Research and live read-only capture: 2026-12-06.

## Notice sources and scope

The capture unions three official public lists, without topic or date filters:

1. [Gestiona notice board](https://laparra.sedelectronica.es/board/) — 3 current notices. The reader visited the board and all 3 document preview pages. Its “Mostrar más” pagination control was absent, so the public list was one page and the shared Gestiona reader reported no truncation. Source rows retain their procedure/category/description and exposure date; the preview pages expose PDF viewer URLs, retained in `adjuntos`.
2. [Municipal website notice board](https://laparra.es/tablon.php) — 1 listed notice, with its [detail page](https://laparra.es/ver.php?pag=75). It is dated 2015-11-23 and titled “Violencia de Género”. The board's date-range search was checked across 2000-01-01 through 2026-12-06 and returned the same one record; no public paging/archive navigation was exposed.
3. [Municipal “Anuncios en el BOP” page](https://laparra.es/bop.php), hosted by Diputación de Badajoz — 4 listed municipal notices. Each detail page is an official Diputación BOP URL and was visited. Records captured: 2274/2026 (2026-06-15), 1828/2026 (2026-05-19), 1789/2026 (2026-05-15), and 1339/2026 (2026-04-21). The list page exposes only these four recent items and no archive or next-page control; its bounded coverage sets `truncated: true` so an incomplete municipal mirror is visible. This limitation concerns that dedicated municipal panel. No general BOP search feed or separate procurement service was added.

The live capture visited 11 notice pages: the Gestiona board plus 3 previews, the municipal notice list plus its detail, and the municipal BOP index plus 4 detail pages. It produced 8 deduplicated notices: 3 Gestiona, 1 municipal website, and 4 BOP. Dates and source metadata are preserved where shown. The BOP source supplies category “Administración Local”; the Gestiona source supplies its published categories and procedures. The records remain pending classification.

Evidence from `municipio.anuncios_runner.update` is in the supplied evidence directory: `anuncios.jsonl` has 8 records and `anuncios_state.json` reports 8 rows, 8 detail/page requests (`clicks`) and `complete: false` because the BOP panel is limited to four recent items. The municipal boards themselves responded successfully; this is partial archive coverage rather than an inaccessible board.

## Planning feed

The official Extremadura [SITEX register of planning instruments](https://sitex.juntaex.es/SITEX/ptofiguras/ripu) is a verifiable municipal planning source. Its live registry table contained 8 La Parra records, including the PGM and amendments PGM.M-001 through PGM.M-007 and PDSU.M-002. The adapter captures each registry identifier, figure, status, registry date and official detail URL as a project record. Registry dates are labeled `fecha_registro` and are not represented as notice publication dates. The feed exposes no geometry in these records, so none is invented.

This register is the planning feed; the municipal notice boards remain the source for general notices, including urbanism announcements. DOE and BOP issue-wide archives were not used as general substitutes for municipal lists.

## Other coverage

`licencias.enabled: false`, `schedule.enabled: false`, and `geocode.jitter_missing: false`. No complete public register of granted licenses or schedule was verified. The portal uses INE code `06099`, province Badajoz, and autonomous community Extremadura.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_parra` passes 3 tests, covering a non-urbanism BOP notice, the municipal mirror and planning record parsers, and second-page Gestiona pagination with deduplication. A live `anuncios_runner.update` returned `status: ok`, 8 notices and `truncated: true` for the exposed BOP panel limit.
