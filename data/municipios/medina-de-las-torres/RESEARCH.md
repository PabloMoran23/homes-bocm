# Medina de las Torres: notice capture research

## Official sources

- [Dedicated municipal virtual board hosted by Diputación de Badajoz](https://accede.dip-badajoz.es/portal/tablonVirtual.do?subseccion=TAB_EDIC&opc_id=175&pes_cod=9&ent_id=53&idioma=1), entity 53, subsection `TAB_EDIC`. The municipality’s [official electronic seat](https://sede.medinadelastorres.es/portal/entidades.do?ent_id=53&idioma=1&pes_cod=9) links to its Tablón Virtual; the Diputación URL is the board itself.
- [Municipal “Tablón de Anuncios” archive](https://medinadelastorres.com/tablon-de-anuncios/), a separate public list with WordPress archive pagination. Pages use `/page/N/` links.

The adapter unions all rows from the dedicated board and all pages of the municipal archive. It does not filter by topic, date, or category; overlapping entries are deduplicated by normalized title and explicit publication date. Board records retain the original table category and expediente. Creation/publication dates are emitted only where explicitly present in the official board table. Some rows on the municipal archive display dates separately in the page layout, but no reliable date value is exposed in the post article markup parsed here, so those dates are left empty.

The provincial BOP general feed and independent procurement services are not part of this municipal capture. The Diputación page is a dedicated Medina de las Torres board, so it is included. The official WordPress “Tablón” contains public notices and announcements across subjects; its posts are retained as a whole.

## Live capture and coverage

Capture run: `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory. Result was `status=ok`, `complete=true`, `rows=940`, `clicks=91` (the runner reports pages after the initial archive page as clicks).

- Dedicated Diputación board: 48 edicts on the returned listing page; all parsed. Fields available include title, original category/type, year/code expediente, creation date, publication date, and detail-page URL. Publication dates in this capture span `2020-01-24` through `2026-10-29`; all 48 have publication dates.
- Municipal WordPress archive: 892 distinct posts across 92 visited pages (10 posts per page on the first pages; the next-page chain ended without a fetch or loop failure). This includes general notices, employment and service announcements as published on the dedicated archive. No publication dates were reliably extractable from article markup in this capture. Post bodies and attachment links were not independently fetched; archive records link to each official post.
- Total union: 940 stable IDs, no duplicate IDs, 48 records with documented publication dates and 892 without. The union is not subject-filtered.

No municipal planning feed with a complete, reliable public inventory was verified. The website has a general [Urbanismo y Obras page](https://medinadelastorres.com/urbanismo-y-obras/), but it does not expose a structured, paginated register or archive of planning instruments. Accordingly `proyectos.enabled=false`. Licences and schedule are disabled; missing-coordinate jitter is false.

## Limits

This is the public content exposed by the two official notice surfaces on the capture date. The adapter marks the result truncated on an archive request error or pagination loop. Board detail pages are linked, but not crawled for document attachments; those attachments remain available from the source detail page. The archive listed no additional page after the last visited page, so the recorded live capture was complete for the exposed lists.
