# Mugardos — INE 15051

Verified live on 2026-12-07. The notice capture is **partial and blocked** because
the official electronic notice board did not serve a page to the public reader.
The municipal website's public publication archive was captured as an official
supplement; it is not treated as a replacement for the missing board.

## Notice sources and coverage

- Official sede board: https://mugardos.sedelectronica.gal/info.0. This is the
  dedicated municipal `Taboleiro de anuncios` reported by the Ayuntamiento and
  indexed by search. Public HTTP requests to `info.0`, `info.12` (the
  transparency notice section), and the sede root returned HTTP 302 redirects
  back to the same URL until urllib stopped with “redirect error that would lead
  to an infinite loop”. No login, write operation, or access-control bypass was
  attempted. This is the blocking coverage gap.
- Official municipal publications archive: https://mugardos.gal/ and its public
  WordPress REST API at
  https://mugardos.gal/wp-json/wp/v2/posts?per_page=100&page=1. The endpoint
  reported five pages. The adapter fetched pages 1–5, 100 rows per page except
  the last, without filtering by date, subject, or category; it also fetched the
  category-name endpoint so the original category labels could be retained.
  The archive exposes general municipal news as well as notices, and its
  completeness as a mirror of the separate sede board is unverified. It is
  therefore supplemental capture only; `truncated` remains true.
- The general BOP de A Coruña and the independent procurement service were not
  included. A dedicated municipal issue archive in the general BOP was not
  discovered; those provincial feeds are outside this capture's scope.

## Live capture

The requested `municipio.anuncios_runner.update` ran with
`manifest._output_dir = evidence/` and wrote `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`.

- Municipal archive pages visited: 5; category metadata request: 1.
- Rows captured: 545; stable post IDs, absolute municipal source URLs, explicit
  publication dates, post titles, original categories and available descriptions
  are preserved. Dates span 2023-10-06 through 2026-12-04; all 545 rows had an
  explicit publication date and category. 544 had body/summary text. 333 posts
  exposed 536 attachment or other content links.
- Year counts: 2023: 25, 2024: 173, 2025: 173, 2026: 174.
- The shared runner marked all new captures `clase: pendiente`. Its state has
  `complete: false` to avoid treating the unavailable official board as empty.
- The primary board's categories, pagination, and archived/expired notices
  remain unknown. The website archive response contained only 545 posts over
  five pages despite larger category totals; no conclusion is made that it
  represents a full notice history.

## Planning and other feeds

- The municipal urbanism page, https://mugardos.gal/urbanismo/normativa-urbanistica/,
  links to SIOTUGA. SIOTUGA's official register at
  https://siotuga.xunta.gal/siotuga/urb?lang=es_ES reports INE 15051, Mugardos,
  `Plan general de ordenación municipal`, approval date 1999-10-19, and status
  `Planeamiento general no adaptado a la LOUG`. Its dedicated inventory page is
  https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=15051.
- The live project capture in `evidence/proyectos.jsonl` contains that one
  verified municipal planning-register entry. No coordinates or geometry are
  supplied. There is no verified public granted-licence feed, so licencias and
  scheduled ingestion are disabled; `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_mugardos`: 3 tests passed. Tests cover a non-urbanism
  public notice, a second archive page, attachment/date/category preservation,
  stable IDs, and the explicit SIOTUGA planning row.
- Live notice update: 545 rows, 4 additional-page transitions, `truncated: true`.
- Live SIOTUGA capture: 1 planning record, no invented geometry.
