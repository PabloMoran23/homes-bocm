# Bimenes source research

## Official notice capture

Primary source: [Tablón de anuncios de la Sede Electrónica de Bimenes](https://bimenes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx), hosted by Sedipualba. The municipal portal links to this e-government seat, and the seat identifies its board as “Anuncios publicados.” Its [RSS feed](https://bimenes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx) is useful for recent updates but is only a short feed, so it is not used as the capture inventory. The same board exposes a public [historical notices archive](https://bimenes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?pub=false), with year selection for 2011–2026 and page selection. The adapter visits the current list, queries every offered archive year, follows each archive page, and reads each notice detail for its published file links. It unions records by the source’s numeric notice ID.

The capture was run read-only through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. Result: **132 unique notices**, 26 in the current list and 106 in the archive; archive results included 93 notices for 2026 and 13 for 2025, and no archived records for 2011–2024. The run visited 20 listing/filter pages or responses (one current list, 16 year queries, and three additional archive pages) and 132 notice detail pages. `anuncios_state.json` reports `complete: true`; no page or detail request failed. The evidence capture is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

All 132 notices expose an explicit exposure start date and end date; published dates range from **2025-12-01** through **2026-12-03**. All 132 detail pages expose at least one attachment link. The board does not expose a per-notice category, procedure, expediente, or description in its public list/detail pages, so those fields remain empty. The page offers area filters (Anuncios, Ayudas y Subvenciones, Bandos, Empleo Público, Ordenanzas y Reglamentos, Órganos de Gobierno, Otras Administraciones, Prespuesto, and Urbanismo), but these are filters rather than per-item values; no category was inferred. The source distinguishes notices by title and provides a stable numeric notice code and downloadable notice documents.

The general [Boletín Oficial del Principado de Asturias](https://miprincipado.asturias.es/ast/bopa/disposiciones) and the separate procurement service are not included: they are not dedicated Bimenes notice board mirrors. The municipal board contains urbanism and other notice topics, so no unrelated provincial or procurement feed is needed to complete this board capture.

## Planning feed and normal project output

The municipality's official [PGO page](https://www.bimenes.es/pgou) publishes the current plan's document inventory. The official [Normativa urbanística page](https://www.bimenes.es/normativa-urbanistica) links to the Principado's [Registro de Planeamiento y Gestión Urbanística](https://www54.asturias.es/rpgur/action/publico/welcome;jsessionid=EVFnqUFFXumt8sc5+MBAMzFt), the official [regional urbanism map viewer](http://visorrpgur.asturias.es:8092/Visor_Urbanismo_RPGUR/Visor/VisorRPGUR.php), the municipal PGO, and documents published in the e-seat. This is a verified planning feed, so `proyectos.enabled` remains true. `update_proyectos` emits the official PGO inventory and its linked plan documents; geometry is not available in that inventory and is not invented. The live local project capture is in `evidence/proyectos.jsonl`.

The municipal site describes the PGO page as the plan's document entry point. The separate regional register is useful for plan validation and the map viewer for spatial layers; neither is an additional notice-board capture source. No public register of granted municipal licences was verified. Schedule capture is disabled because no official municipal works schedule was found.

## Configuration and validation

- INE code: `33006`; province: Asturias; autonomous community: Asturias.
- `licencias.enabled: false`, `schedule.enabled: false`, `geocode.jitter_missing: false`.
- Parser tests use `unittest` and cover a non-urbanism employment notice, stable IDs, documented dates, and multiple-page traversal. Command passed: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bimenes`.
