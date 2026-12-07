# Quart de les Valls: source review

## Municipal notices

The official [Sedipualb@ seat](https://quartdelesvalls.sede.dival.es/default.aspx) identifies itself as the Ajuntament de Quart de les Valls and links to the [municipal notice board](https://quartdelesvalls.sede.dival.es/tablondeanuncios/default.aspx). The seat's [legal notice](https://quartdelesvalls.sede.dival.es/aviso-legal.aspx) names the municipality as the site holder. This is a dedicated municipal board hosted on a provincial platform, within scope.

The adapter reads both exposed lists without a subject or date filter:

- [Anuncios publicados](https://quartdelesvalls.sede.dival.es/tablondeanuncios/default.aspx): one unpaginated list page, 27 notices in the live capture.
- [Public `pub=false` listing/archive](https://quartdelesvalls.sede.dival.es/tablondeanuncios/default.aspx?pub=false): six pages, navigated through the public ASP.NET page selector; 180 notices in the live capture.
- [Municipal board RSS](https://quartdelesvalls.sede.dival.es/tablondeanuncios/tablon_rss.aspx): 20 entries, all present in the two full list views. Kept as a useful subscription link; it does not add uncovered notices.

Each distinct list record links to an official notice detail page. The live reader visited every listed detail page and collected the notice title, municipal notice code, displayed exposure start/end dates and document attachment links. The list pages currently expose category filters (Anuncios, Ayudas y subvenciones, Bandos, Empleo público, Ordenanzas y reglamentos, Órganos de gobiernos, Presupuesto and Urbanismo), but do not assign a per-notice category in the public rows or detail pages. The exposed detail pages also do not provide a separate procedure or description field. These values are therefore omitted rather than inferred from titles. All records enter the shared pipeline as `pendiente`.

The following are useful related sources, not additional notice-board feeds:

- [Sedipualb@ public procedures](https://quartdelesvalls.sede.dival.es/catalogoservicios.aspx) and [public case search](https://quartdelesvalls.sede.dival.es/carpetaciudadana/buscar_expedientes.aspx?tipo=PUBLICOS&u=int). Procedure forms and a case-search page do not constitute a complete notice archive.
- The [BOP de Valencia](https://bop.dival.es/) is the general provincial gazette. It is not included as a separate feed; notices in the municipal board already link to their published documents where provided.
- Independent procurement platforms are not captured as separate feeds. Municipal tender notices and their attachments on the municipal board are included.

## Live capture evidence

Ran `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-06 UTC. The resulting local evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Visited 7 list pages (1 published list and all 6 archive pages) and 181 unique notice detail pages: 188 pages total.
- Captured 181 unique notices after deduplicating the two lists. The board RSS's 20 entries were all covered.
- The list explicitly displayed exposure start and end dates for all 181 notices, spanning 2023-04-24 to 2026-12-02. These are stored as `fecha_publicacion` and `fecha_fin` as displayed by the board.
- All 181 records expose a municipal notice code and at least one attachment URL; 307 attachment links were found and each has a title.
- The source did not expose per-record category, procedure, or description fields. No dates or metadata were filled from inference.
- Runner state reports `complete: true`, `rows: 181`, and 5 archive-page postbacks. No list, detail, or pagination failures were observed.

## Planning and licences

The [official works-procedure page](https://quartdelesvalls.sede.dival.es/carpetaciudadana/tramite.aspx?idtramite=19818) exposes application forms and an ICIO tax ordinance, not a planning-document inventory or a feed of planning cases. The [MIVAU municipal planning inventory](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf) lists a 2015 Plan General for Quart de les Valls, but this is an inventory entry, not a reliable public feed with the plan documents. No authoritative, accessible planning feed was verified, so `proyectos.enabled` is false. No granted-licence register was verified, so `licencias.enabled` is false. The portal's application forms are not treated as granted licences.
