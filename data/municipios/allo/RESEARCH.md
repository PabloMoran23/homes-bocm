# Allo — INE 31012

## Official notice sources

- [Municipal website](https://www.villadeallo.org/) links to the current electronic
  seat, [Sede Electrónica ALLO](https://allo.sedipualba.es/).
- The seat's [published notices](https://allo.sedipualba.es/tablondeanuncios/default.aspx)
  is the current municipal board. Its [RSS feed](https://allo.sedipualba.es/tablondeanuncios/tablon_rss.aspx)
  mirrors recent published entries.
- The board exposes a public [retired-notice history](https://allo.sedipualba.es/tablondeanuncios/default.aspx?pub=false)
  with an all-years selection and a page selector. The adapter reads the all-years
  view across every page, without subject, category, or date filtering, and unions
  it with the current published view by stable notice ID.
- The board's area selector lists Actas de Pleno, Acuerdos y Resoluciones de
  Alcaldía, Bandos, Contratación de bienes, servicios y obras, Edictos, Empleo
  público, Otras AAPP – Gobierno de Navarra, Otras AAPP – Otros, Otros anuncios,
  Sorteos y concursos, and Subvenciones recibidas (publicidad). Capture uses
  “Todas las áreas.”

The legacy address [villadeallo.sedelectronica.es](https://villadeallo.sedelectronica.es/board/)
responds with a “Sede Electrónica se encuentra temporalmente inactiva” page. The
municipal website links to Sedipualba as its current seat, which provides the
public board and archive used here.

The general [Boletín Oficial de Navarra](https://bon.navarra.es/) and the separate
[Portal de Contratación de Navarra](https://portalcontratacion.navarra.es/) are
useful publication sources, but neither was included as a municipal board: no
dedicated Allo notice-board mirror or municipality-specific issue archive was
verified there. The seat itself lists a “Contratación” area, and those board
notices are captured.

## Planning feed (separate from notices)

The official Gobierno de Navarra [urban planning information page](https://gobiernoabierto.navarra.es/es/transparencia/informacion-materia-urbanismo)
links to SIUN, the [Sistema de Información Urbanística de Navarra](https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html).
SIUN documents approved municipal instruments and has a public paginated API;
the government also publishes a municipal-plan inventory dataset at
[IDENA](https://idena.navarra.es/descargas/INFOTU_Pol_PlanUrbMun.zip). The adapter
queries SIUN's Allo-filtered “Planeamiento General Vigente por Municipio” list,
follows each instrument detail, and preserves available definitive dates,
expedientes, procedures, descriptions, and document links. This is the verified
planning feed configured for the separate projects output.

Live SIUN capture returned 10 instruments in one list page and 10 detail pages:
1 Plan General Municipal, 5 Planes Especiales de Actuación Urbana, 2 Estudios de
Detalle, 1 Ordenanza, and 1 Convenio de Gestión. Their explicit definitive dates
range from `2021-08-31` through `2026-11-12`. The records expose 37 documents in
total, across 3 instruments; some records have no expediente number or documents
in the SIUN detail response. SIUN does not return project-specific geometry or
coordinates, so all geometry fields remain null and `publication_ready` is false.
The capture is saved separately as `evidence/proyectos.jsonl`.

## Live capture and coverage

Live read performed through `municipio.anuncios_runner.update` with the manifest
output redirected to the supplied local `evidence/` directory. The result was
`status: ok`, 115 notices, 3 pagination postbacks, `truncated: false`, and
`anuncios_state.complete: true`.

- Listing pages visited: 1 current published page and all 4 pages of the public
  retired-notice archive (5 list pages total).
- Results: 6 notices in the current view and 109 in the archive; no duplicate IDs
  across the union. All 115 detail pages were opened.
- Metadata captured for all 115: source title, absolute official detail URL,
  stable notice ID / source notice code, publication range start and end, detail
  page seal-of-time date, and at least one official attachment URL (229 attachment
  links total).
- Explicit dates in the captured source range from `2024-06-03` to `2026-12-04`;
  exposure-end dates range from `2024-07-22` to `2100-11-30`. Dates are copied
  only from the board's displayed date range or detail seal of time.
- The public detail pages do not expose a per-notice category, procedure,
  expediente number, or narrative description in their public markup. The board
  has area filter choices, but does not show the selected area on each row or
  detail, so no area/category or procedure is inferred. The board's numeric
  “Código de anuncio” is retained as `documento_id` / `codigo_anuncio`.
- The all-years public archive returned entries dated from June 2024 onward.
  The archive UI offers year choices back to 2011; it did not provide additional
  results outside the all-years listing during this read. No older record is
  synthesized.

`evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the live
capture locally. New rows remain `pendiente` for subsequent shared-pipeline
classification. The SIUN project output is separate from announcement capture.
Licences and schedule are disabled and missing-coordinate jitter is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_allo`
passes 2 deterministic tests, including a non-urbanism employment notice and a
two-page list traversal/postback.
