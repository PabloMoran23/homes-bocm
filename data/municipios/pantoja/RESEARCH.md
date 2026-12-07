# Pantoja — INE 45128

Verified live on 2026-12-05. The official municipal electronic notice board is
the Gestiona board at <https://pantoja.sedelectronica.es/board/>. The capture
uses the shared `municipio.gestiona_board.read_board` parser with no subject,
category, or date filters.

## Official notice sources

- <https://pantoja.sedelectronica.es/board/> — the electronic seat's official
  **Tablón de anuncios**. The listing exposes all current notices and paginates
  with session-bound “Mostrar más” AJAX requests. A live read visited the
  initial listing and followed 3 AJAX pages (4 listing responses total). The
  board showed “Mostrando: Todos”; no separate archive or other official
  municipal notice list was exposed by the listing or seat navigation.
- <https://pantoja.sedelectronica.es/info.0> — official seat homepage with a
  recent-notice teaser and link to the full board; not a separate archive.
- <https://pantoja.es/> and <https://pantoja.es/noticias/> — official municipal
  website and general news section. The news section is useful context, but is
  not presented as an official notice board or gazette and is not a second feed.
- <https://pantoja.sedelectronica.es/contractor-profile-list> — the seat links
  to this separate contractor profile. It is not a dedicated municipal notice
  board/archive, so it is outside this capture.
- <https://bop.diputoledo.es/> — the general Boletín Oficial de la Provincia
  de Toledo is useful for formal publication cross-checks, but is not a
  dedicated Pantoja municipal board or issue archive and is outside this
  capture.

## Live capture and metadata

The requested `municipio.anuncios_runner.update` run wrote
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. It returned
`status=ok`, 31 notices, 3 clicks, and `truncated=false` (`complete=true`). The
31 IDs are unique and source-namespaced by the shared reader using the
Gestiona host and document ID. All 31 records have explicit publication dates,
expedientes, procedures, categories, descriptions, document IDs, and absolute
official preview-document URLs. No listing row supplied a separate end date.
Publication dates range from 2022-12-27 through 2026-12-05. The official
preview-document URL is retained for each notice; it leads to the document
page, where the source offers its copy/download action.

The captured set spans subjects including employment, subsidies, rules,
municipal meetings, tax and service notices, and energy. For example,
“NO ATENCION AQUALIA 7 DICIEMBRE” is retained alongside notices about the
Plan Corresponsables and local ordinances. No subject filter is used.

Pantoja routes through the adapter hook to the shared Gestiona reader. If an
AJAX page fails after the initial listing, the adapter returns the notices
already read with `truncated=true`; the runner persists those rows and marks
the state incomplete. An initial-page failure remains a failed capture. The
60-click reader cap was not reached during the live read.

## Planning and other coverage

No reliable municipal planning/project inventory or planning feed was
verified. Individual planning announcements remain captured on the general
notice board, but it is not a structured, authoritative planning register;
therefore `proyectos.enabled=false`. No public register of granted licences
was verified, so `licencias.enabled=false`. The independent procurement
profile and general provincial gazette remain useful links, but are outside
the requested municipal-board scope. Schedule ingestion is disabled and
missing coordinates are not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_pantoja` — 2 tests passed. They cover a non-urbanism
  water-service notice, a second listing page, and preservation of partial
  notices with `truncated=true` after an intermediate page failure.
- Live `anuncios_runner.update` — 31 rows, 3 AJAX page requests,
  `truncated=false`; metadata counts and date range are listed above.
- `code_accepted: true` — parser tests and the live capture both succeeded.
