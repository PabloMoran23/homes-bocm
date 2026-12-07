# Bordils municipal source research

Capture reviewed: 2026-12-06. Public, read-only requests only.

## Official notices

The municipal homepage links its **e-Tauler** to the Diputació de Girona / AOC-hosted dedicated Bordils board. The legacy link redirects to the current public e-Tauler application:

- [Bordils e-Tauler](https://tauler.seu-e.cat/inici?idEns=1702550006) (entity `1702550006`)
- Public list API: `https://tauler.seu-e.cat/api/edictes?page=0&size=500&sort=dataPublicacioEfectiva%2Cdesc&ens=1702550006&locale=CA`
- Public notice detail: `https://tauler.seu-e.cat/api/edictes/{id_edicte}?ens=1702550006&locale=CA`
- Signed evidence: `https://tauler.seu-e.cat/api/edictes/{id_edicte}/evidencia?ens=1702550006`
- Public attachment resolver: `https://tauler.seu-e.cat/api/documents/{uuid}/info?ens=1702550006`

The list API returned 491 municipal notices and reported one page at the configured page size of 500. The list includes both `ACTIU` and `HISTORIC` records; historic entries were included. The adapter does not filter by subject or date. It visits all returned list pages, deduplicates on the board's entity-scoped notice ID, and follows every record with detail and signed-evidence requests. Each record keeps its source detail and evidence links, categories, description, board status, publication/withdrawal dates, available source file name, and resolved attachment endpoint(s).

Live capture through `municipio.anuncios_runner.update` wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`:

- Records: 491; unique IDs: 491; list pages visited: 1; detail/evidence lookups attempted: 491 each.
- Runner state: `complete: true`, `rows: 491`, `clicks: 1`.
- Publication dates: 491 records, 2016-02-15 through 2026-11-17.
- Withdrawal dates: 484 records, 2018-12-13 through 2026-12-31; the other 7 did not expose one.
- Original category: present on all 491 records (34 distinct category strings); original board status retained.
- Description and source file name: present on all 491 records. Detail responses supplied at least one attachment resolver on all records.
- Procedure and expediente fields were not populated by the capture: no separate procedure was present in the list/detail responses, and the signed evidence supplied a `FITXER` name but no non-empty `EXPEDIENTE` value in this capture. No value was inferred.
- No list, detail, or evidence request failed; no truncation was reported.

The e-Tauler is the municipal board mirror hosted by the provincial administration and is in scope. General BOP Girona issues and the independent procurement profile are separate services, not feeds of this dedicated municipal board, so they are not merged into the notice capture. The board itself includes notices from varied subjects, including employment, planning, rules, finance, aid and other municipal matters.

## Planning feed

The municipality publishes a dedicated current planning inventory at [Planejament urbanístic](https://www.bordils.cat/ca/medi-ambient-i-serveis-tecnics/urbanisme/planejament-urbanistic/). The page identifies the current Normes subsidiàries and links the document set through the official municipal document mirror, as well as planning modifications 1/2022 and 1/2025 through the municipal transparency site. This is a verified source separate from the notice capture and is enabled as the projects feed.

The live inventory parser wrote 11 rows to `evidence/proyectos.jsonl`: the current planning document and plans, plus the two listed modifications. The page did not document publication or approval dates for those rows, so dates are left empty. No project geometry was verified; output rows have null coordinates and `publication_ready: false`. Useful related source: [Catalonia's planning register (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/).

No public register of granted building/activity licences was verified. Licences and schedule are disabled; missing-coordinate jitter is disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bordils` passed 4 tests. Coverage includes a non-urbanism employment notice, a two-page source fixture, source evidence metadata, and the municipal planning inventory parser.
