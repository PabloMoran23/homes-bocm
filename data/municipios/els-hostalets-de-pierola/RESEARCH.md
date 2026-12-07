# Els Hostalets de Pierola: notice and planning capture

## Official sources

- **Municipality-specific e-TAULER board**: [board](https://tauler.seu-e.cat/inici?idEns=816290004), [RSS](https://tauler.seu-e.cat/api/rss?ens=816290004&locale=ca). The municipality's [official e-TAULER link](https://seu-e.cat/ca/web/hostaletsdepierola) identifies the board with `idEns=816290004`. The RSS declares 17 results and `itemsPerPage=100`; one feed response returned all 17.
- **Municipal “Anuncis oficials” archive**: [archive](https://elshostaletsdepierola.cat/temes/anuncis-oficials/). The archive exposes 19 HTML pages (20 cards per page except the last); its public WordPress API reports 357 posts over four list pages. The adapter reads the public API at `https://elshostaletsdepierola.cat/wp-json/wp/v2/posts?categories=40&per_page=100&page=N&_fields=id,date,link,title,content,categories`, resolves the category ID by its stable slug, and reads category names to preserve the published taxonomy. Article content provides available source document links.
- **Municipal project and planning inventory**: [Urbanisme](https://elshostaletsdepierola.cat/urbanisme/). The page lists project folders/documents and planning records, including municipal Google Drive links and a record in the [Catalan Urban Planning Register](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/263107).

## Live capture

Read-only capture ran through `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/` on 2026-12-05. It returned `status=ok`, `truncated=false`, and 374 deduplicated notices in `evidence/anuncios.jsonl`; state is `complete=true` in `evidence/anuncios_state.json`.

- Feeds/pages visited: one e-TAULER RSS response (17 results); one municipal archive category lookup, four archive post-list pages (357 posts), and one category-term lookup; the project inventory page was read once separately.
- The union contains 17 e-TAULER records and 357 archive records (374 total; no cross-source title/date duplicates were present in this capture). IDs are stable source-scoped IDs: `hostalets-et-<edict id>` and `hostalets-web-<WordPress post id>`.
- All 374 captured notices have an explicit publication date, from `2015-09-09` through `2026-12-02`. Source category/type is retained: e-TAULER values include `ANUNCI`, `ACTA`, and `EDI`; the municipal archive preserves its WordPress category labels.
- Attachment links were present on 72 notices (121 links total). Other notices have no attachment links exposed in the retrieved RSS or post content. Procedure/expediente fields are retained where exposed; the e-TAULER RSS does not expose a separate procedure field.
- Five duplicate title/date records between the RSS and archive were merged, retaining the source list links and available attachment union.

## Planning output and limits

The verified municipal Urbanisme inventory produced 36 records in `evidence/proyectos.jsonl`: 27 numbered project entries and 9 planning entries. The page exposes record titles and linked folders/documents but no publication/approval dates or verified coordinates. Those values remain empty; `publication_ready` is false. `proyectos.enabled=true`; licences and schedules remain disabled and missing-coordinate jitter is false.

The RSS's 17-result total fits its 100-item page size, and the municipal archive's four API pages were all read. No listing gaps, repeated pages, or page failures occurred in the successful capture. Direct e-TAULER detail URLs serve a client-side app shell to a plain HTTP reader, so item details beyond the RSS fields were not independently extracted from those detail views. The municipal archive supplied the additional historical notices and its linked documents. The general BOPB and independent procurement service are not municipal-board feeds and are outside this capture; the municipal board is not considered incomplete for omitting them.

The municipally linked project folders may be hosted on Google Drive; their URLs are kept as published. No external service was modified.
