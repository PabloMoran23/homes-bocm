# Sant Joan de les Abadesses — INE 17167

Verified live on 2026-12-05. Announcement capture uses the AOC e-TAULER
dedicated municipal mirror linked by the municipality's transparency portal.
It captures every list page returned by the public API without filtering by
topic, category, status, or date. The normal project inventory is kept separate
and uses the Generalitat's RPUC municipal query.

## Official announcement sources

- [Municipal transparency page for the notice board](https://seu-e.cat/ca/web/santjoandelesabadesses/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
  describes the e-TAULER and links to the AOC hosted [municipal board](https://tauler.seu-e.cat/inici?idEns=1716740003).
- The [municipal notice-board index](https://www.santjoandelesabadesses.cat/ca/perfil-del-contractant-2?catid=67&id=1513%3Atauler-d-anuncis&view=article)
  also advertises an older board archive through 2013-05-06. Its live response
  from this capture was a SiteGuard anti-bot interstitial, so those records could
  not be checked or captured. This known coverage gap keeps the result
  `truncated` even when the accessible AOC pages are fully read.
- The separate contractor profile is linked from the municipal portal. It is a
  procurement service rather than the notice-board mirror and is outside this
  capture. No general BOP de Girona feed was added.

## Live e-TAULER capture

The AOC client uses the public `GET /api/edictes?page=N&ens=1716740003&locale=ca`
endpoint. No filters are sent. The API reported 754 notices and returned all 754
across pages 0–75 (10 rows per page except the last); the reader visited 76 list
pages and deduplicated to 754 globally stable IDs. The records include 748
`HISTORIC`, 5 `ACTIU`, and 1 `NO_VISIBLE` tag. The notice capture retains all of
them because the board list itself returned them.

Dates explicitly returned in the list ranged from 2017-01-09 to 2026-11-27;
publication dates were present for all 754 and end dates for 744. The API also
provides title, description, board status, and classification. There were 324
distinct classification strings. The detail endpoint was attempted for each
listed item: 753 succeeded, exposing 1,533 stable document/evidence links;
procedure names and separate expediente numbers were not provided by the API
for these records (the board ID is retained as the expediente fallback).

One historical row, `1716740003_1441`, returned HTTP 403 with the official
message that the notice is not visible. Its public list-row fields remain in the
capture; its attachments and detail metadata are unavailable. This, together
with the separate pre-2013 archive blocked by SiteGuard, makes
`anuncios_state.complete` false. The adapter returns the accessible union with
`truncated=true`, so a partial read cannot retire older stored notices.

The `anuncios_runner.update` live local capture returned `status: ok`, 754 rows,
76 pages and `truncated: true`. `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json` contain the runner output. The evidence directory
also preserves each raw AOC list page, the successful detail payloads, the
failed-detail response, the official municipal source-page responses, and the
raw planning query response.

## Planning feed

The official [transparency planning page](https://seu-e.cat/ca/web/santjoandelesabadesses/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic)
links directly to the Generalitat's [RPUC municipal query](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=17167).
Its public basic-search API returned `totals=41` and all 41 rows in one request
with `rpp=100`; this is the verified planning feed used by the adapter. The
inventory preserves every returned row, including plans that name another
municipality in the primary municipality column. Explicit record dates ranged
from 1996-09-20 to 2025-11-17 (34 of 41 rows); the basic query supplied no
approval/publication dates. The result list has no project geometry, so
coordinates remain null and `publication_ready` is false. The live local adapter
capture produced 41 rows in `evidence/proyectos.jsonl`.

## Validation and limits

- Tests run with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_joan_de_les_abadesses`:
  3 tests passed, including retention of an employment notice and pagination
  across multiple source pages.
- No dates are inferred from capture time. Notice IDs use the AOC entity and
  document ID; planning IDs use the RPUC record code.
- Licences and scheduled ingestion are disabled; no public grant register was
  verified. Missing geocodes are not jittered.
