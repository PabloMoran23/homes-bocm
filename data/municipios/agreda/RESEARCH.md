# Ágreda — INE 42004

## Official notice coverage

The capture source is the [Ágreda electronic notice board](https://agreda.sedelectronica.es/board/), hosted by the municipality's official Gestiona seat. The municipal [homepage](https://www.agreda.es/) links to this board and to the public BOP and state procurement profile. The seat's [home page](https://agreda.sedelectronica.es/info.0) also exposes the latest notice summaries.

The main board is the all-category listing, not a subject-filtered view. The municipal site additionally links to category-specific Gestiona board pages: [Tablón de Anuncios](https://agreda.sedelectronica.es/board/975040b6-f59b-11de-b600-00237da12c6a/) and the [Ordenanzas Municipales board](https://agreda.sedelectronica.es/board/97521486-f59b-11de-b600-00237da12c6a/). A live read of these yielded 3 and 26 records respectively; their document IDs are subsets of the main board's 32 records. They do not expose distinct notices, so the shared reader's main `/board/` listing captures their union without duplication. The HTML exposes a search form and “Mostrar más” pagination, but no separate expired-notice archive or historical listing. All currently exposed rows were read, including older ordinance notices dating to 2016.

The separate [Boletín Oficial de la Provincia de Soria](https://bop.dipsoria.es/) is linked from the municipal homepage. It is the general provincial gazette, not a dedicated Ágreda board or issue archive, so it is not included in the municipal capture. The [state procurement profile](https://contrataciondelestado.es/wps/portal/!ut/p/b1/jY7LDoIwFES_xS-4l9JWWCKlPIKC8tB2Q1gYg-GxMX6_1bi1MrtJzskMaFAOY5x7jBIXLqDn_jnc-sewzP347pp3NCrCUCYEvcoVSHLRNDwxNWYGUDaArPOZG9I2a0tepTFimkiRNw4zOl_n448E-M8_g7Yj5AvYLn4Ay4dDskxXUAbbdkEbHYPUd7HYncxQVu7rMiYOIoUalIBJj1L66Z32weYFBMfDog!!/dl4/d5/L2dJQSEvUUt3QS80SmtFL1o2XzRFT0NDRkgyMDhTM0QwMkxEVVU2SEgyMEcy/) is also a separate procurement service and is not included.

## Live capture and evidence

On 2026-12-06, the shared Gestiona reader accessed `https://agreda.sedelectronica.es/board/`, loaded the initial listing and followed one “Mostrar más” AJAX page. It returned 32 notices, 1 pagination click, `truncated=false` and `complete=true`. Every captured row had an explicit publication date (range `2016-05-16` through `2026-11-13`). The reader preserved the official title, preview-document URL, expediente, procedure, source category and description where supplied. Dates are normalized to ISO `YYYY-MM-DD`; no dates were inferred. Notices include employment, such as “Anuncio del orden de prelación definitivo y constitutivo de la Bolsa de Trabajo. Guardería”, as well as ordinances, rules, and other subjects. All are left as pending classification.

Local evidence from `anuncios_runner.update` is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` (32 rows; complete). The configured capture uses the shared Gestiona reader and official all-category board URL.

## Planning, licences and schedules

The municipal [Urbanismo page](https://www.agreda.es/Urbanismo) links to the [Normas Urbanísticas Municipales](https://www.agreda.es/normas-urbanisticas-municipales) and [Plan Especial de Protección](https://www.agreda.es/plan-especial-de-proteccion) pages. These are static instrument-document pages, not an inventory/feed of individual urban-planning projects or dated project decisions. Their links include the plan documents, but no reliable current project feed was verified, so `proyectos.enabled=false`. The notice board remains the capture source for any public planning notice it publishes. No public register of granted licences or municipal event schedule was verified; `licencias.enabled=false` and `schedule.enabled=false`. Missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_agreda` passes 2 deterministic tests, including a non-urbanism employment notice and a multi-page result retaining both pages' records. The live capture through `municipio.anuncios_runner.update` returned `status=ok`, 32 rows, 1 click, `truncated=false`.
