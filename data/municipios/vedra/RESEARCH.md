# Vedra — INE 15089

Verified against the public official sources on 2026-12-07. The notice capture is
complete for the records exposed by the municipality's official tablon and its
public date-search archive; the independent live capture produced 265 unique
notices with no failed pages or truncation.

## Official notice sources

- [Sede electrónica, Taboleiro de anuncios (Galego)](https://sede.vedra.es/sxc/gl/informacion/tablon/index.html)
  — the official municipal board, operated on the SXC platform of the Diputación
  da Coruña. It lists all subjects together, including employment, elections,
  taxes, grants, proceedings and planning. Each item links to its official detail
  page.
- [Tablón de anuncios (Castellano)](https://sede.vedra.es/sxc/es/informacion/tablon/index.html)
  — the same board in Spanish. It is a language version of the same official
  notice source, not a separate list to union.
- Example detail and source document: [Plan Estratégico de Subvenciones, posted
  2026-11-03](https://sede.vedra.es/sxc/gl/informacion/tablon/2026/ANUNCIO_PROG_20261103083014035.html).
  Its detail page exposes expediente `2026/A013/000001`, an attached PDF and the
  publication receipt.

The board says the unfiltered view shows the 100 newest items and directs users
to its date search to find others. The adapter therefore reads all ten numbered
pages of the visible list and searches the archive from 1900-01-01 through the
current year end. A live broad search returned more than 100 records without a
pagination cap; the ten visible pages and archive are deduplicated by the stable
announcement identifier from each detail URL. The archive query returned 267
listing rows; two duplicate IDs were collapsed into the 265-record union.

The department heading shown on every list card is retained as `categoria` (for
example, `SECRETARÍA` or `SERVIZOS SOCIAIS`); the board does not expose a distinct
subject-category or procedure field. The adapter preserves the title, explicit
publication date, detail URL, detail text, expediente where present, and every
attachment/publication receipt link. Dates were not inferred from filenames or
capture time.

## Live capture and evidence

Executed `municipio.anuncios_runner.update` with `manifest._output_dir` set to
`evidence/` using the required local Python environment.

- Listing requests: 10 numbered visible-board pages plus 1 broad archive search
  page. Runner reports `clicks: 10` because the first page is not a click.
- Detail pages visited: 265.
- Captured union: 265 unique notices; 265/265 have explicit publication dates,
  from `2013-02-20` through `2026-11-20`.
- Metadata present: department/category 265; expediente 238; non-empty detail
  description 262; 248 notices with attachments/publication receipts and 266
  attachment links in total. No separate procedure value is published.
- State: `complete: true`, `truncated: false`, 265 rows. The earliest result in
  the public archive search was 2013-02-20; searching 1900-1999 returned no
  notices. No pages failed and no source cap was reached.
- Local evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The official site also links the [BOP da Coruña](https://bop.dacoruna.gal) and
the municipal [Perfil do Contratante](https://www.concellodevedra.es/gl/taxonomy/term/14).
The general provincial gazette and separate procurement service are useful
related sources but are not part of this municipal board capture. The board
itself is the municipality's dedicated official publication list hosted by the
Diputación platform.

## Planning output

- [PXOM page](https://www.concellodevedra.es/gl/node/33) publishes the current
  Plan General de Ordenación Municipal, states that it was approved in 2007, and
  links six PDF volumes.
- [Planeamiento de Desarrollo](https://www.concellodevedra.es/es/content/planeamiento-de-desarrollo)
  publishes two further planning documents: the PEPIP Louzao modification and
  the Plan Especial de Ponte Ulla.
- The adapter emits the PXOM as one record with its six documents and one record
  per development plan (three records total). It leaves exact dates and geometry
  empty where the pages do not provide a complete date or usable geometry. The
  official [Xunta plans in progress](https://medioambiente.xunta.gal/en-curso)
  is a useful additional planning reference; it is not a municipal notice board.
- Local evidence: `evidence/proyectos.jsonl`; live backfill returned three rows
  and eight distinct plan documents. `publication_ready` remains false because
  no verified plan geometry is provided by these pages.

No reliable public register of granted licences was verified, so
`licencias.enabled` is false. Scheduled ingestion is disabled. The notice board
and plan pages were publicly readable without authentication; no external site
was written to.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vedra`
  — 3 tests passed. Tests cover a non-urbanism employment notice, two-page
  pagination and union, and expediente/attachment parsing.
- Live notice update: `status: ok`, 265 rows, `clicks: 10`, `truncated: false`.
- Live planning backfill: `status: ok`, 3 rows, 8 distinct documents.
