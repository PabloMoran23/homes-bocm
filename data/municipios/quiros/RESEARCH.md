# Quirós — INE 33053

Investigated and captured live on 2026-12-06 using public, read-only HTTP access.

## Official municipal notice sources

- Current municipal sede: <https://quiros.sedelectronica.e-ayuntamiento.es/>. Its home page links to the electronic notice board and explicitly links the previous board as “Acceso tablón electrónico anterior a 01/10/2025”.
- Current SEDIPUALB@ notice board: <https://quiros.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx>. The municipal area is the `Ayuntamiento de Quirós` area (area ID 61). The unfiltered board also offers separate areas for courts, other administrations, and registries; those unrelated areas are excluded.
- Current board archive: <https://quiros.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?pub=false>. This public view exposes expired notices and has its own page selector. Captured in addition to the current-publications view.
- Current board RSS: <https://quiros.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx>. It returned 20 items, so it was not treated as an exhaustive list; the HTML board and its page selector were used.
- Previous official municipal board/archive: <https://quiros.sede.e-ayuntamiento.es/action/infopublica?method=enter>. Its table has groups for the municipal authority, Principado, and other institutions. Only the dedicated “01.- Nuestro Ayuntamiento” table was captured; the general Principado and unrelated notices were excluded.
- Official municipal employment information page: <https://www.quiros.es/seleccion-de-personal-y-provision-de-puestos> directs readers to the electronic board. It is a useful link, not a separate list.

The current board's public selector provides 2 pages for current publications (30 + 8 municipal notices) and 3 pages for its expired-publication archive (30 + 30 + 3). The previous board exposes 81 municipal notices on its public archive page. Each listed notice's public detail page was read; duplicate IDs across lists are collapsed. The live union contains **182 unique notices**: 38 current-board publications, 63 current-board archive records, and 81 legacy-board records. The current and archive views did not overlap in this capture.

The reader visited 6 municipal list pages (2 current, 3 archive, 1 legacy), followed the current-board area's and page selector's 5 postbacks, and fetched the 182 public notice detail pages. `anuncios_state.json` records `complete: true`, `rows: 182`, and `clicks: 5`. No list/detail request failed and no loop or cap was reached.

All 182 records have an explicit publication date. The current board also documents an end date for all 101 current-plus-archive records; the range includes its explicitly published 9999-12-31 sentinel. The legacy archive's “Fecha Prevista Fin de la Publicación” cells were empty, so no end dates were assigned. Available attachments were captured as official URLs (101/101 current-board notices and 79/81 legacy notices). These board views do not expose original category or procedure fields; titles, publication dates, end dates where shown, detail URLs and attachment links were preserved. No subject, category, or date filtering was applied.

A general BOPA is not an additional municipal board, and the independent profile-of-contractor service is not part of this capture. The municipal board itself includes notices that refer to BOPA publications. Useful official links: [BOPA](https://miprincipado.asturias.es/bopa), [Quirós profile of contractor](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=QREHBVl3wvk%3D).

## Planning feed and normal project output

The municipality's official [Normativa urbanística page](https://www.quiros.es/normativa-urbanistica) links the [Principado de Asturias Registro de Planeamiento y Gestión Urbanística (RPGUR)](https://www54.asturias.es/rpgur/action/publico/busquedaConsulta?method=listPublico) and the [regional urban-planning map viewer](http://visorrpgur.asturias.es:8092/Visor_Urbanismo_RPGUR/Visor/VisorRPGUR.php). RPGUR is a public, searchable municipal planning register, so `proyectos.enabled` remains true and the adapter writes the register results separately to the normal projects output.

The live Quirós query returned 10 instruments in one page: 3 marked vigente, 2 histórico, and 5 en tramitación. Names, register type, state, expediente when supplied, and the official instrument detail URL are recorded. The result list provides no verified geometry or explicit publication dates, so no dates or coordinates were inferred and `publication_ready` is false. This is a planning-instrument register snapshot, not an inventory of individual works or building permits. Licences remain disabled because no public granted-licence register was verified; schedule is disabled and missing-coordinate jitter is off.

## Evidence and validation

- Live notice output and state: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` (182 rows, complete).
- Separate live RPGUR output: `evidence/proyectos.jsonl` (10 rows).
- Saved list-page, RSS and representative detail response bodies: `evidence/source/`.
- Parser validation: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_quiros` — 4 tests passed, including a non-urbanism bando and multi-page pagination fixtures.

All source requests were anonymous and read-only. No external records or services were modified.
