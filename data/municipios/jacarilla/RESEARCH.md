# Jacarilla — INE 03080

Verified live on 2026-12-06. The municipality's official site links its **Tablón de
Anuncios** to the Jacarilla eSede Gestiona board. The shared Gestiona reader
captured all rows it exposed at that time: 44 notices, with no pending “Mostrar
más” page and `truncated: false`. No subject, category, or date filters were
applied.

## Notice sources reviewed

- [Municipal website](https://www.jacarilla.es/) — identifies the Tablón de
  anuncios and links it to the electronic seat.
- [Official municipal notice board](https://jacarilla.sedelectronica.es/board/)
  — Gestiona board. Three listing pages were visited (initial page plus two
  “Mostrar más” requests); 44 unique records were returned. The board did not
  expose another page after request 2. Its listing exposes document/preview URL,
  title, expediente, procedure, original category, description, and publication
  date. No end dates were present. Every row linked to its official document
  preview; the board listing itself did not expose separate attachment fields.
- [Documents under public consultation](https://transparenciajacarilla.diputacionalicante.es/informacion-de-relevancia-juridica/documentos-expuestos-a-informacion-publica/)
  — dedicated municipal transparency mirror hosted by Diputación de Alicante.
  The page reviewed explicitly reported that no documents were exposed to
  public consultation. It states that ended consultations are removed from this
  current list; no archive was offered there.
- [Municipal ordinances and regulations](https://transparenciajacarilla.diputacionalicante.es/informacion-de-relevancia-juridica/ordenanzas-municipales-y-reglamentos/)
  — reference corpus with links and BOP issue/date citations. Reviewed as a
  useful legal-information mirror; it is not presented as an announcement list
  or a Jacarilla-specific issue archive, so it was not merged into the notice
  capture.
- [BOP Alicante consultations](https://sede.diputacionalicante.es/consultas.bop/)
  — the general provincial gazette is useful for researching notices, but is a
  province-wide issue service and no dedicated Jacarilla issue archive was
  found. It is outside this municipal-board capture. The municipal board is not
  marked incomplete for omitting the general BOP or the separate procurement
  service.

## Capture fields and counts

The saved live capture contains 44 rows, 44 unique stable Gestiona IDs and 44
document IDs. All 44 rows have a title, absolute official preview URL, expediente,
description, original category, original procedure, and explicit publication
date. Published dates range from **2023-05-11** to **2026-12-03**. No row has an
explicit end date. Category counts: Ayudas y Subvenciones 40, Anuncios 3,
Ordenanzas y reglamentos 1. Original procedure counts: Subvenciones Solicitadas a
Otra Administración 33, Concesión de Subvenciones 7, Procedimiento Genérico 2,
Aprobación o Modificación de Ordenanza Fiscal Reguladora 1, Disposiciones
Normativas 1. New notices are left `clase: pendiente` for the shared classifier.

Evidence files from the live read are in the requested workspace evidence
directory: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. State
records `clicks: 2`, `rows: 44`, and `complete: true`.

## Separate planning output

- [Official Urbanismo page](https://www.jacarilla.es/el-ayuntamiento/urbanismo/)
  — a live municipal document inventory linking the PGOU norms and plan sheets,
  plus the public-participation document for Modificación Puntual nº 1. The
  adapter preserves two planning records and their linked documents in
  `evidence/proyectos.jsonl`; it emits no approval or publication dates because
  none are stated in the inventory page. This is a document inventory, not a
  geometry feed; records are not marked publication-ready and no coordinates
  are inferred.
- [Urbanismo y medio ambiente transparency page](https://transparenciajacarilla.diputacionalicante.es/informacion-de-relevancia-juridica/urbanismo-y-medio-ambiente/)
  — links to the Generalitat Valenciana planning-document repository and says
  there are no environmental documents in this transparency section. The
  municipality's page already supplies the current planning inventory used for
  project output.

No public register of granted licences was verified. Manifest settings keep
`licencias.enabled: false`, `schedule.enabled: false`, and
`geocode.jitter_missing: false`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_jacarilla` — 3 tests passed. Tests cover a non-urbanism employment notice, two-page board traversal, original metadata/date preservation, and planning inventory links.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` pointed at the workspace `evidence/` directory — `status: ok`, 44 rows, 2 additional-page requests, not truncated.
- Live planning inventory extraction — `status: ok`, 2 planning records.
