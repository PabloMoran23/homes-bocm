# Cortes — INE 31078

## Official notice sources

- [Municipal electronic notice board](https://cortes.sedelectronica.es/board/) —
  official Gestiona board linked as “Tablón de anuncios” from the Cortes
  electronic office. It exposes title/document, case file, procedure, original
  category, description, publication date and an official preview-document link.
  The first page is continued through Gestiona's “Mostrar más” session request;
  the shared reader follows it until the board hides the continuation control.
- [Cortes municipal website](https://www.cortes.es/) — official site; it links to
  the electronic office and publishes news, but no separate complete notice-board
  archive was found there.
- The board's own pages did not expose a distinct public archive endpoint during
  review. The board contains its currently exposed list; older notices no longer
  shown there are not treated as an accessible archive.

The Navarra official gazette and procurement portal can contain legally relevant
Cortes publications, but are general feeds rather than a dedicated Cortes board
or municipal issue archive. They are outside this municipal capture. The municipal
website's news articles are not treated as a second notice feed.

## Capture and metadata

The manifest enables the shared Gestiona reader at the official board URL, so all
current board rows are retained without category, subject or date filters. Stable
IDs combine the Gestiona host and its document UUID. Each row preserves the source
URL, title, explicit publication/end dates where shown, file, procedure, original
category, description and source cells. Missing dates remain empty. Newly captured
rows are marked pending classification by the common runner.

On the live verification run (2026-12-06 local date), the first list page exposed
10 notices. The reader made 1 “Mostrar más” request, confirmed the continuation
control was hidden, and reported a complete board: 10 notices, 1 click, not
truncated. The displayed publication dates span 2025-12-30 through 2026-11-24;
no end dates were supplied. All rows supplied a title, case file, procedure,
original category, description, publication date and official document-preview
URL. Original categories present include `Anuncios`, `Bandos` and `Órganos de
gobierno`. `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` hold the
exact captured records and state.

No reliable municipal planning-project inventory/feed was found. The municipal
site and official electronic office provide individual documents and transparency
content, but not a verified complete project feed, so `proyectos.enabled` is
false. Public granted-licence coverage was not verified (`licencias.enabled:
false`). Scheduling is disabled and missing-coordinate jitter is off.

## Validation

`python -m unittest municipio.test_cortes` covers a non-urbanism fiscal notice,
metadata/date extraction and two-page Gestiona pagination with end-of-list
detection. A live local capture was run with the manifest output directory pointed
to the job evidence directory; no external site was modified.
