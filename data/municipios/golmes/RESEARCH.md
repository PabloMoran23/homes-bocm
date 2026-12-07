# Golmés — INE 25099

## Official notice sources

- [Ajuntament de Golmés — Tràmits](https://www.golmes.cat/tramits) exposes a
  dedicated **Tauler Electrònic** link to the AOC e-TAULER at
  [https://tauler.seu.cat/inici.do?idens=2509970005](https://tauler.seu.cat/inici.do?idens=2509970005).
  The service redirects to `https://tauler.seu-e.cat/inici?idEns=2509970005`.
  This is the municipality-specific notice board and includes separate active
  and historic lists. Both were captured, without category, subject, keyword,
  or date filters.
- The board's public JSON API is hosted at `https://tauler.seu-e.cat/api`. The
  active list is `POST /edictes` with `state=1`; the historic archive is the
  same list with `state=2`. Each response reports `totalPages`. Pagination was
  followed for both lists to their reported ends. Public record details come
  from `/api/edictes/{id}?ens=2509970005&locale=ca`; attachment resolver links
  come from `/api/documents/{uuid}/info?ens=2509970005`. The output stores these
  stable public resolvers rather than short-lived signed file URLs.
- The municipality's [Golmés electronic headquarters](https://golmes.eadministracio.cat/)
  and its linked `info.0` route returned a redirect loop in the live check.
  No login or access control was bypassed; the publicly linked AOC e-TAULER is
  the verified official alternative.
- [seu-e.cat's Golmés transparency portal](https://seu-e.cat/ca/web/golmes)
  links to a separate edicts-and-notices transparency page. That page is an
  index and directs users to the dedicated e-TAULER rather than exposing a
  second notice list. Its personnel, urban-planning, procurement, and other
  transparency sections are not treated as notice-board feeds. The general
  BOP de Lleida and independent procurement service are also outside this
  municipal board capture.

## Live capture

Captured on 2026-12-06 using the local `municipio.anuncios_runner.update` with
`manifest._output_dir` set to `evidence/`. It visited 20 list pages total:
1 active page (state 1) and 19 historic pages (state 2), followed by 452 public
detail records. The result contains 452 unique notices: 1 active and 451
historic. The runner state reports `complete: true`, `clicks: 20`, and `rows:
452`. Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

Every record has a public board detail URL, source ID, title, source description,
ISO publication date, original classifications and tags, state, and public
attachment resolvers when provided. The board returned dates from 2016-10-27
through 2026-03-05; no publication dates were missing. Original classifications
include subjects such as Recursos Humans, Recursos Econòmics, Urbanisme,
Contractació pública, Ordenances i reglaments, Govern, and Població. All
captures remain pending classification. Detail data supplied 903 attachment
resolver links across the notices and expediente references for 4 notices.
Procedure and expediente fields are left empty when the source provides none.

## Planning and licences

- The [municipal urbanism page](https://www.golmes.cat/ajuntament/urbanisme)
  exposes a document link for the isolated POUM 1/2020 modification, not a
  complete or regularly updated register of municipal planning projects. It is
  not a reliable planning feed, so `proyectos.enabled` is false with that
  coverage limitation documented in the manifest.
- No public register of granted building or activity licences was verified;
  `licencias.enabled` is false. `schedule.enabled` and
  `geocode.jitter_missing` are false.

## Validation and coverage

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_golmes` — 2 tests passed. Tests cover a non-urbanism employment notice, original metadata, ISO dates, stable IDs, and pagination across active and historic lists.
- Live `anuncios_runner.update` — `status: ok`, 452 rows, 20 list pages,
  `truncated: false`.
- No public list or page failures occurred. The only inaccessible alternative
  was the redirect-looping legacy electronic-headquarters endpoint; the
  municipality-linked AOC mirror supplied the complete accessible board and
  archive. General provincial gazette and procurement feeds are not claimed as
  missing municipal-board coverage.
