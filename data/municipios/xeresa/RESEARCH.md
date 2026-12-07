# Xeresa municipal portal research

## Notice sources

- **Official electronic board:** [https://xeresa.sedelectronica.es/board/](https://xeresa.sedelectronica.es/board/). This is the municipality's Gestiona electronic notice board. The manifest enables announcements and points the shared Gestiona reader to this exact public URL. The live reader loaded the board once; it exposed four rows and no “Mostrar más” control, so it made zero pagination requests. The reader returned `truncated: false` and the runner wrote `complete: true`.
- **Sede home teaser:** [https://xeresa.sedelectronica.es/info.0](https://xeresa.sedelectronica.es/info.0) is titled “Tauler d'anuncis” and advertises the latest notices, with a link to the full board. It is a short teaser, not an additional listing. Direct anonymous HTTP access looped through redirects during this research; the dedicated `/board/` remained readable and was used as the authoritative source.
- **Municipal transparency portal:** [https://ajuntamentxeresa.org/portal-de-transparencia/](https://ajuntamentxeresa.org/portal-de-transparencia/) links to topic-based disclosures hosted on the sede. These are transparency records, not another public notice list or board, so they were not treated as notice sources.
- The board HTML exposes no archive/history link, date filter, or additional list. No separate municipal archive was linked from the board. The BOP de València is a general provincial gazette, not a dedicated Xeresa issue archive; individual BOP notices linked or reproduced on the municipal board remain captured there. It is therefore outside this municipal capture. Useful general gazette link: [https://bop.dival.es/](https://bop.dival.es/).

The capture is an unfiltered union of the four rows on the official board. Each row carries the Gestiona document-preview URL, title, explicit publication date, expediente, original procedure, original category, and description where supplied. The preview page includes a “Descarregar una còpia” action for the electronic document. No coordinates or dates have been inferred. All four records remain `clase: pendiente` for later classification.

## Live capture (2026-12-06)

Run with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, calling `municipio.anuncios_runner.update` with the loaded manifest's `_output_dir` set to `evidence/`.

- Result: `status=ok`, 4 rows, 0 pagination clicks, `truncated=false`.
- Pages visited: `https://xeresa.sedelectronica.es/board/` (one initial page; no next-page request was exposed).
- Available dates: 4/4 publication dates. Range: 2025-01-16 through 2026-12-04.
- Available metadata: titles, expediente, procedure, category, descriptions, preview/document links, and explicit publication dates for all 4 records; end dates are not shown.
- Source categories: Anuncis (3), Edictes (1). Source procedures: Procediment Genèric (3), Seleccions de Personal i Provisions de Llocs de treball (1).
- Records: 7. ANUNCI RESOLUCIO APROVACIO LLISTAT DEF ESCOLETA NADAL 26 (2026-12-04); BOPV núm. 233 03.12.26 Anunci llistat prov admesos promoció interna C2 Oficial Segona de manteniment i obres (2026-12-03); CALENDARIO_FISCAL_2026 (2026-01-20); LLISTA DEFINITIVA JURAT POPULAR 2025-2026 (2025-01-16).
- Evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Projects and other feeds

The official [Urbanisme page](https://ajuntamentxeresa.org/urbanisme-dep/) describes the department and links to application procedures, but exposes no inventory of plans, planning cases, or municipal projects. Publicly available official materials verify a PGOU and individual DOGV/BOP publication notices, but those gazettes are publication channels rather than a reliable municipal planning feed. A national summary, a forestry planning page, and the general provincial gazette are not substitutes for a municipal planning inventory. Accordingly, `proyectos.enabled` is false with the coverage reason in the manifest. `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false.

Relevant verified references:

- [Official municipal Urbanisme page](https://ajuntamentxeresa.org/urbanisme-dep/) (service information and application links).
- [VAERSA planning detail for Xeresa](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/422) (fire-prevention planning rows; not an urban-planning case feed).
- [DOGV announcement about the Xeresa PGOU detail study](https://dogv.gva.es/datos/2025/06/30/pdf/2025_14543_es.pdf) (one publication, not a complete plan inventory).
- [Ministerio de Vivienda y Agenda Urbana municipal planning summary](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf) (summary, not an update feed).

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_xeresa` passes. The deterministic tests cover a non-urbanism fiscal-calendar notice, original metadata/date preservation, and a two-page “Mostrar más” read through the shared Gestiona reader.
