# Fines — INE 04044

## Official sources and scope

- [Gestiona notice board](https://fines.sedelectronica.es/board/) is Fines's
  active electronic notice board. The capture uses the shared `read_board`
  reader, including its session-bound “Mostrar más” pagination.
- [Fines municipal notice board on the Diputación site](https://www.fines.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad.xsp?p=Fines)
  is a dedicated municipal mirror. It exposes notice detail links with stable
  `documentId` values and source categories/procedures. The adapter follows its
  exposed next-page links and fetches each detail page for explicit dates and
  attachments.
- The Diputación's [published tablón query documentation](https://www.dipalme.org/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=5B4D5ACCE8847FA4C1256CEC002F04FB&p=dipalme)
  confirms a public historical archive view for each entity. The Fines archive
  query currently redirects to the internal Diputación staff login. No login or
  access workaround is used; archive coverage is therefore partial and the
  result remains `truncated`.
- The general BOP de Almería, BOE, and the independent state procurement
  platform are linked from the municipal portal but are separate feeds, so
  they are not included in this municipal-board capture.

## Capture notes

The live capture records all exposed Gestiona categories, including employment,
contracts, governance, budget, subsidy and urbanism notices. It also unions
dedicated CMSDIP mirror items by stable board/document IDs. Dates are retained
only when explicitly given by the source, normalized as `YYYY-MM-DD`; source
category, procedure, expediente, description and attachments are kept where
available. New rows remain pending classification in the shared pipeline.

The Junta de Andalucía's [EAE planning-resolution register entry for Fines](https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/10044)
provides one planning record, expediente `EAE/AL/023/17`, for the partial
urban plan. It documents the admission resolution dated 2018-02-20 and the
environmental scope document dated 2019-01-31, with source document links.
This is a narrow planning-register capture, not a complete active-project
inventory. No public granted-licence register was verified. Licences and
schedule remain disabled; `geocode.jitter_missing` is false. The portal's
legacy historical archive query is a verified access gap, not evidence that
the archive is empty.

## Validation

`python -m unittest municipio.test_fines` covers a non-urbanism employment
notice, source category/procedure preservation, multi-page traversal,
deduplication, repeated-page truncation, and the Junta planning record's
documented dates. Live capture results and evidence paths are recorded with
the job run.

## Live local run — 2026-12-06

`municipio.anuncios_runner.update` wrote to the job's `evidence/` directory.
The shared Gestiona reader visited the initial page and one “Mostrar más”
response (`clicks=1`) and captured 29 notices. All 29 have publication dates,
from 2025-02-17 through 2026-11-30. Available original categories were
Anuncios (12), Órganos de gobierno (5), Contratación (4), Empleo Público (3),
Ayudas y Subvenciones (3), Urbanismo (1), and Ordenanzas y reglamentos (1).
Records retain titles, source URLs, dates, descriptions, expediente, category
and procedure when provided. All rows remain pending classification.

The dedicated CMSDIP board returned five linked notices during initial source
verification; its raw HTML is preserved in `evidence/dipalme_fines_board_snapshot.html`.
During the runner capture request it returned a public anti-bot challenge page,
so these mirror entries could not be refreshed or added to that run. The public
archive query returned a staff login page, preserved in
`evidence/dipalme_fines_archive_login.html`. No authentication was attempted.
The run therefore reports `truncated=true`; the 29 notices actually emitted by
the runner and its state are preserved in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`.

The Junta planning parser captured one planning record to
`evidence/proyectos.jsonl`; it retains both documented resolution dates and all
three official document links exposed by the register.
