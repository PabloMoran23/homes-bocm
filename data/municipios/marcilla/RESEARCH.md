# Marcilla (31163)

## Official sources

- The Ayuntamiento’s [electronic notice board](https://marcilla.sedipualba.es/tablondeanuncios/) is hosted by Sedipualba. The sede identifies the Ayuntamiento as its owner in its [legal notice](https://marcilla.sedipualba.es/aviso-legal.aspx).
- The board links to its [public retired-notice archive](https://marcilla.sedipualba.es/tablondeanuncios/default.aspx?pub=false). It exposes an all-years list, page selector, and area filters. The adapter traverses the all-years archive pages and queries each listed area to retain the source category.
- The municipal [transparency page for planning, environment, and housing](https://www.marcilla.es/transparencia/informacion-sobre-ordenacion-territorial-urbanismo-medio-ambiente-y-vivienda/) links to the [Plan Especial de Desarrollo y Ordenación de las Huertas de Ocio Tradicionales](https://www.marcilla.es/plan-especial-de-desarrollo-y-ordenacion-de-las-huertas-de-ocio-tradicionales/), including 18 official PDF documents. This is a verified municipal planning publication, but it does not provide project geometry or explicit publication/approval dates; the project record leaves those values empty and is not publication-ready.
- The municipal website’s older [sedelectronica.es board address](https://marcilla.sedelectronica.es/board) returned an official “Sede Electrónica se encuentra temporalmente inactiva” page during this capture. The currently linked Sedipualba board and its public archive are the working official alternatives.

The municipal homepage also links a dedicated “Tablón de anuncios” to the old inactive address, while its current electronic sede presents the working Sedipualba board. Municipal news and event listings are not separate notice boards and are not included. The general [Boletín Oficial de Navarra](https://bon.navarra.es/) and the [Navarra public procurement portal](https://portalcontratacion.navarra.es/) are useful official feeds but are province-wide / separate procurement services, not dedicated Marcilla board mirrors, so they are outside this capture.

## Capture method and coverage

`MarcillaAyuntamientoAdapter.read_anuncios()` reads the current board and the retired-notice archive, posts read-only Sedipualba WebForms page/area selections, deduplicates by the stable notice code, and opens each notice detail page. It does not filter notices by subject or category. Area filters are necessary because the unfiltered table does not show the assigned area; the source lists these areas: Acuerdos y resoluciones municipales, Bando, Convocatorias y concursos, Edictos, Empleo público, Otras AAPP – Gobierno de Navarra, Otras AAPP – Otros, and Otros anuncios.

Live capture was run with `municipio.anuncios_runner.update` and `manifest._output_dir` set to `evidence/` on 2026-12-06. Result: **582 unique notices**, `truncated: false`, `complete: true`.

- Current board: 17 notices.
- Public retired archive: 565 notices across 19 all-years pages. The exposed year selector spans 2011–2026; year-specific checks returned no notices for 2011–2023 and 66, 244, and 255 notices for 2024, 2025, and 2026 respectively, matching the 565 archive records.
- Total list/detail pages visited: 53 list or filtered-list responses and 582 detail responses. All pages succeeded. `anuncios_state.json` records 51 list interactions after the two initial list pages and confirms completeness.
- Category counts: Acuerdos y resoluciones municipales 186; Otros anuncios 142; Edictos 97; Convocatorias y concursos 78; Bando 42; Empleo público 37. The two “Otras AAPP” areas returned no records in this snapshot.
- Explicit date ranges were available for all 582 notices. The first date spans 2024-10-10 through 2026-12-04; the listed end dates are preserved as `fecha_fin`. Dates are normalized to ISO format.
- Notice code is preserved as `documento_id` and `expediente`; every row has its official detail URL and category. The detail pages exposed 1,031 downloadable attachment links across 582 notices. No non-empty description or procedure text was exposed by the detail templates in this capture.

The generated evidence files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. No page or category request failed, and no truncation or known list cap was reached.

## Configuration and limits

The manifest sets `codigo_ine: '31163'`, `provincia: Navarra`, `comunidad_autonoma: navarra`, `anuncios.enabled: true`, and the official Sedipualba board URL. Licences and schedule are disabled; missing-coordinate jitter is disabled. Planning remains enabled for the verified municipal plan page. Its output has no invented dates or coordinates, and `publication_ready` is false because geometry is unavailable.

The archive is the public set exposed by Sedipualba at capture time. The inactive legacy sede address cannot be read as an additional board. The capture does not include unrelated Navarra gazette notices or the separate procurement platform.
