# Villalba del Alcor research

## Official sources captured

- [Gestiona electronic notice board](https://villalbadelalcor.sedelectronica.es/board/) — read with the shared `municipio.gestiona_board.read_board` reader. The live read visited the initial page and four Wicket “Mostrar más” responses (five board responses total), returned 44 unique records, and ended with `truncated=false`.
- [Municipal website: Otros / Anuncios](https://www.villalbadelalcor.es/es/ayuntamiento/otros/) — three linked notices, including an environmental declaration, a convention notice and a planning public-information notice.
- [Municipal website: Oposiciones](https://www.villalbadelalcor.es/es/ayuntamiento/opsiciones/) — 18 employment-process documents from its public archive. The page lists documents but does not document publication dates; no dates were inferred from filenames or year references.
- [Municipal contracting profile: Licitaciones](https://www.villalbadelalcor.es/es/ayuntamiento/perfil-del-contratante/licitaciones/) — the exposed list has two pages. Both were visited; 10 municipal archive entries were captured with their linked detail pages and attachments.
- [Municipal contracting profile: Adjudicaciones](https://www.villalbadelalcor.es/es/ayuntamiento/perfil-del-contratante/adjudicaciones/) — one list page and four linked entries were captured with detail pages and attachments.

The capture deduplicates by stable source/document identity and contains 79 records: 44 Gestiona board records and 35 municipal website records (3 announcements, 18 employment archive documents, 10 tender archive entries and 4 award archive entries). All 79 IDs are unique. All records have an absolute source URL; linked document URLs are preserved as `url_documento` or `adjuntos` where available.

The source explicitly supplies dates for all 44 board records and for the 14 contracting-profile records. The board dates range from `2022-01-26` to `2026-12-02`; the contracting profile displays `2016-02-23` for its entries. The municipal announcement and employment archive pages do not display publication dates, so their date fields remain empty. Other available metadata includes board expediente, procedure/category, description, board document URL and attachment links; website pages provide titles, descriptions and attachments.

Raw source-page snapshots, the five live Gestiona response bodies, the captured JSONL and runner state are preserved under the job's `evidence/` directory. The source index is `evidence/sources/sources.json`; the board response URLs and capture counts are in `evidence/sources/gestiona-pages.txt`.

The municipal website's TLS certificate chain was not trusted by the local Python requests environment. Its pages were fetched read-only from links discovered on the official municipal domain with certificate verification disabled; redirects were checked to remain on the official site host. This is recorded as a source transport limitation.

## Coverage checks and exclusions

- The sede home page at [info.0](https://villalbadelalcor.sedelectronica.es/info.0) links to the electronic board. No separate board archive control or historical view was exposed; the reader reached the end of the currently exposed active board.
- The municipal [Publicaciones Oficiales page](https://www.villalbadelalcor.es/es/ayuntamiento/publicaciones-oficiales/) exposed no publication records during review.
- The municipal [Urbanismo page](https://www.villalbadelalcor.es/es/servicios/urbanismo/) is descriptive, not an expediente feed. The [Ordenanzas library](https://www.villalbadelalcor.es/es/ayuntamiento/ordenanzas/) includes static documents such as the adapted PGOU/NNSS, but offers no reliable current planning feed. Therefore `proyectos.enabled=false`; no project records or coordinates were inferred.
- The general [Boletín Oficial de la Provincia de Huelva](https://sede.diphuelva.es/opencms/system/modules/gsede/elements/contenido/BOP.jsp) and independent procurement platforms are not captured as municipal feeds. The first-party municipal contracting-profile archive above is captured. Omission of the general BOP is not a gap in the municipal board capture.

The live capture completed without inaccessible source pages, failed pagination, repeated-page loops or caps. `anuncios_state.json` reports 79 rows, four Gestiona clicks and `complete=true`. Licences, schedule and missing-coordinate jitter remain disabled as required.
