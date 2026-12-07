# Villalón de Campos — INE 47214

## Official sources checked

- Municipal electronic office and notice board: [https://villalondecampos.sedelectronica.es/board/](https://villalondecampos.sedelectronica.es/board/). The board is operated on Gestiona (`*.sedelectronica.es`) and uses its public “Mostrar más” AJAX pager. The public home page also exposes the board and links to the separate [contractor profile](https://villalondecampos.sedelectronica.es/contractor-profile-list). The contractor profile is a separate procurement service, not part of this notice-board capture.
- Autonomous community planning register: [PLAU, Villalón de Campos, Valladolid](https://servicios.jcyl.es/PlanPublica/lmuni_plau.do?provincia=47). The official list identifies the municipality as Villalón de Campos and lets users request all documents and historical records. Its result action is `searchVPubDocMuniPlau.do` with province `47`, municipality `214`, historical toggle `bIncluirHist=S`, and 15 results per page.
- Useful separate publication reference: [Boletín Oficial de Castilla y León](https://bocyl.jcyl.es/). It carries general regional/provincial official publications, so it is not merged into the municipal board capture. The municipal board is the authoritative primary notice list for this adapter.

The municipal board response was readable anonymously. Its first response contained ten rows and a “Mostrar más” control; two successive AJAX pages returned additional rows and no further control. No separate public archive link or date/category search list was exposed from the board page. The board itself already exposes older notices (back to 2015 in this capture), so no arbitrary date cutoff was applied. No unrelated general provincial gazette or independent procurement feed was added to the capture.

## Live notice capture

Captured on 2026-12-06 using the shared `municipio.gestiona_board.read_board` reader through `municipio.anuncios_runner.update`; `manifest._output_dir` pointed to the local `evidence/` directory. Three list pages were visited (initial board plus two AJAX “Mostrar más” requests). Result: **27 notices**, **2 clicks**, `truncated=false` / state `complete=true`.

The notices include every returned category: 18 `Ordenanzas y reglamentos`, 5 `Órganos de gobierno`, 2 `Urbanismo`, 1 `Anuncios`, and 1 `Presupuesto`. All 27 have a source URL, title, explicit publication date, expediente, procedure, original category, and description. Publication dates range from 2015-08-11 through 2026-10-16 (distinct dates: 2015-08-11, 2015-08-25, 2016-02-11, 2026-09-17, 2026-10-16). No end date was exposed. Records are captured without subject filters and remain `clase: pendiente` for subsequent classification.

Local evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning output and limits

The official PLAU result list for INE 47214 returned two planning instruments in one page: `PLAN GENERAL DE ORDENACIÓN URBANA` (agreement 1994-07-28, publication 1994-11-17, PLAU document 279707) and `PP SECTOR EA-1` (agreement 1989-06-01, publication 1989-07-17, document 279708). The adapter requests the public historical-record view and follows later offsets if the register exposes them. It keeps stable identities from the PLAU document ID and preserves the published figure, dates, source listing URL, and official document-list links.

The register provides no verified municipal geometry for these instruments; no coordinates are inferred. `publication_ready` is false and geometry fields are null. The 2026 PGOU/DIE documents in the municipal notice board remain announcements and are captured there; they were not relabelled as a new approved project because PLAU has not yet registered them as planning instruments. No public granted-licence feed or execution schedule was verified. Therefore licences and schedule are disabled, and missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villalon_de_campos` — 2 tests passed. Tests cover a non-urbanism notice on a second page and PLAU source dates/document identity.
- Live announcement runner: `status=ok`, 27 rows, 2 AJAX clicks, `truncated=false`.
- Live PLAU reader: `status=ok`, 2 rows, 1 list page.
