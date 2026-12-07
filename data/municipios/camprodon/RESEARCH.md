# Camprodon — INE 17039

Verified live on 2026-12-06. The public notice capture returned nine records from
the municipality's electronic notice board, with no truncation. New records are
left pending classification for the shared pipeline. The planning feed contains
one verified current PGOU dossier linked by the municipality to the Generalitat's
RPUC; it has no verified geometry, so `publication_ready` is false.

## Notice sources and coverage

- https://www.camprodon.cat/ajuntament/gestio-municipal/tauler-anuncis/ — HTTP
  200. This official municipal page says its electronic board contains notices
  and documents covering grants, subsidies, edicts, public employment,
  ordinances, regulations, governing bodies, budget and urban planning. It says
  the board exposes expediente, publication date, procedure, category and
  description. Its public links for aid/subsidies, notices, edicts, public
  employment and budget are informational pages directing residents to the
  same electronic board; no separate public lists were found on those pages.
- https://camprodon.eadministracio.cat/board/ — HTTP 200, the linked official
  municipal board. The live page showed `Mostrant: Tots` and nine current
  notices. One table page was visited; there was no pagination control, archive
  selector or historical list in the public page. The shared `gestiona_board`
  reader parsed all nine rows with zero clicks and `truncated: false`. All nine
  carry the published category `Anuncis`; procedure, case number, description,
  publication date and official preview-document link were preserved where
  exposed. Publication dates range from 2025-01-27 through 2026-11-26. Several
  records concern staff selection, plenary meetings, delegations and fiscal
  registers, confirming that the capture is not urbanism-filtered.
- https://seu-e.cat/ca/web/camprodon/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis
  — official transparency mirror; HTTP 200 and points to the same
  `camprodon.eadministracio.cat/board/` source, so it is not counted twice.

No public archive or additional dedicated municipal gazette was linked or
exposed by these official pages during verification. The live result is a
complete snapshot of the exposed current board. Withdrawn or otherwise
historical items are not available through a public archive on the pages
verified. The general BOP de Girona and the separate public procurement profile
are separate services, not municipal board mirrors; they are outside this
capture scope. Useful links: the Diputació's [BOP historical archive](https://www.ddgi.cat/arxiugeneral/?page_id=244)
and Camprodon's [contracting profile](https://contractaciopublica.cat/es/perfils-contractant/detall/810938?categoria=0).

## Planning and other feeds

- https://www.camprodon.cat/ajuntament/gestio-municipal/pla-general-urbanistic/
  — HTTP 200. The municipal page links “PGOU Text refós modificacions fins
  desembre 2014” to the specific official RPUC dossier
  https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/267837/documents.
  This is the verified planning feed used for the normal project output; one
  stable PGOU record is emitted, with no inferred publication/approval date and
  no invented coordinates.
- https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=17039&set-locale=ca
  — Generalitat MUC spatial-planning viewer linked by the municipal
  transparency page. It is a useful map/consultation link, not an additional
  extractable project list in this adapter.
- https://www.camprodon.cat/ajuntament/gestio-municipal/pla-general-urbanistic/normativa/
  and https://www.camprodon.cat/ajuntament/gestio-municipal/pla-general-urbanistic/planols/
  — municipal supporting normative documents and plan/memory pages; retained as
  useful references, not duplicated as separate project records.

No public granted-licence register was verified. `licencias.enabled` and
`schedule.enabled` are false, and `geocode.jitter_missing` is false.

## Evidence and validation

The live capture was run with
`manifest._output_dir = evidence/` using
`municipio.anuncios_runner.update`. `evidence/anuncios_state.json` reports
`rows: 9`, `clicks: 0`, `complete: true`, and board URL
`https://camprodon.eadministracio.cat/board/`. `evidence/anuncios.jsonl`
contains the nine records and preserves source categories, procedures, dates,
expedientes, descriptions and preview links. `evidence/proyectos.jsonl`
contains one planning record. Raw official board, municipal board index and
planning page responses are preserved in `evidence/`.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_camprodon`
passes four deterministic tests: verified planning extraction and missing-source
rejection, preservation of a non-urbanism notice's original fields, and shared
reader pagination over a two-page fixture. The live board itself currently has
one exposed page.
