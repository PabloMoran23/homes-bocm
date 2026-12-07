# Alfarràs — INE 25013

Live research and capture: 2026-12-06. The public notice capture uses three
municipality-specific sources and preserves their union. It does not ingest the
general provincial gazette or the separate procurement platform.

## Notice sources

- [Official Gestiona notice board](https://ajuntamentalfarras.eadministracio.cat/board/)
  — HTTP 200. The shared `municipio.gestiona_board.read_board` reader returned all
  7 current notices from one board page (0 “Mostrar más” requests). All 7 expose
  a publication date, original category, procedure, and description; the linked
  notice documents are retained. The official board URL is configured in the
  manifest.
- [Municipal Edictes i Anuncis archive](https://ajuntamentalfarras.cat/edictes-i-anuncis/)
  — HTTP 200, one page, no pagination controls. It exposes 118 unique links to
  files under the municipality's own `/wp-content/uploads/` archive. All are
  retained as source-linked records, including non-urbanism content and the
  linked attachments. The archive index does not publish dates, categories, or
  procedures alongside those links, so these fields are left empty.
- [AOC e-TAULER for Alfarràs](https://tauler.seu-e.cat/inici?idEns=2501380001)
  — the older `tauler.seu.cat` URL redirects to this public application shell.
  Its public [RSS archive](https://tauler.seu-e.cat/api/rss?ens=2501380001&locale=ca&page=1)
  reports 2 entries in 1 page. The public detail API provides their titles,
  descriptions, classification, publication/withdrawal dates, and stable
  document resolver links. The 2025 strategic subsidy plan duplicates a Gestiona
  entry by title and publication date and is merged into that record with its
  e-TAULER source ID and URL retained. The distinct 2019 jury notice remains a
  separate record. Publication dates range from 2019-01-10 to 2025-12-27 for
  this source; the strategic plan has the explicitly listed withdrawal date
  2026-12-31.

The live union contains **126 notices**: 7 Gestiona, 118 municipal archive, and
1 additional e-TAULER record after one cross-source duplicate was merged. The
complete capture includes 8 distinct explicit publication dates spanning
2019-01-10 through 2026-12-03. Gestiona supplies dates, categories, procedures,
and descriptions for all 7 current entries. The AOC detail page supplies the
original classification and description for both RSS entries; only the
additional 2019 entry remains a standalone capture. New captures are marked
`pendiente` by the shared pipeline. `anuncios_state.json` reports
`complete=true` and `truncated=false`.

Useful but out of capture scope: the general [BOP de Lleida](https://ebop.diputaciolleida.cat/bop/)
and the separate Generalitat [contracting service](https://contractaciopublica.cat/).
Neither is a dedicated Alfarràs municipal notice board or issue archive.

## Planning and other feeds

The municipality's [Urbanisme page](https://ajuntamentalfarras.cat/urbanisme/)
is a dedicated document index. It yielded 6 named instruments with 12 attached
planning documents: the Normes subsidiàries, the listed NSP modifications, the
Pla especial Zona Enher, and the Pla especial for the Camí natural de la Noguera
Baixa. The index explicitly gives 1990-12-19, 1995-01-18, and 2015-12-04 for
three instrument groups; the other two groups have no date shown. These records
are exposed through the normal project output with `publication_ready: false`.
The page provides no verified project geometry, so coordinates remain null.

No public register of granted licences was verified. Licences and schedule are
disabled, and missing geocodes are not jittered.

## Capture evidence and validation

The live capture was run through `municipio.anuncios_runner.update` with the
manifest output directory set to `/home/pablo/.local/state/homes-luna-municipios/jobs/alfarras/1/workspace/evidence/`.
It returned `status: ok`, 126 rows, 0 pagination clicks, and no truncation. The
planning adapter wrote 6 rows to `evidence/proyectos.jsonl`. Raw HTML/XML pages
and the two public e-TAULER detail JSON responses are preserved under
`evidence/sources/`; the capture output includes `anuncios.jsonl` and
`anuncios_state.json`.

The adapter intentionally uses source-based stable IDs and exact normalized
title plus publication date to merge duplicate board mirrors. RSS pagination,
shared Gestiona pagination, archive parsing, explicit planning dates, and
mirror merging are covered by deterministic tests:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alfarras
5 tests passed
```
