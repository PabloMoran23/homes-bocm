# Bellcaire d'Urgell — INE 25047

## Official notice sources

- [Municipal e-seu landing page](https://seu-e.cat/ca/web/bellcairedurgell) exposes a dedicated **Tauler d'edictes** link to the AOC e-TAULER. The link resolves to [Bellcaire's e-TAULER](https://tauler.seu-e.cat/inici?idEns=2504790004), with authority identifier `2504790004`.
- The [municipal eadministracio site](https://bellcairedurgell.eadministracio.cat/info.0) exposes a separate **Tauler d'anuncis** section. Its indexed public page showed three active entries dated 2026-10-29, 2026-11-24, and 2026-12-02 (page capture/search index checked 2026-12-06). Direct HTTP reading during local capture redirected from `/info.0` to `/info.0` repeatedly, so those entries and any additional pages could not be enumerated. The adapter retries this official board URL on every capture and reports it as a coverage gap.
- The dedicated mirror's public API is `https://tauler.seu-e.cat/api/edictes?page={page}&size=25&sort=dataPublicacioEfectiva%2Cdesc&ens=2504790004&locale=ca`; each row is expanded at `/api/edictes/{id}?ens=2504790004&locale=ca`, and each exposed document at `/api/documents/{uuid}/info?ens=2504790004`. The reader follows the API's `totalPages`, deduplicates by stable edict identifier, and preserves original classifications, tags, dates, description, references, and document URLs.
- The municipal page's entries and the e-TAULER archive are not interchangeable. The e-TAULER was fully listed as returned, but it contains historical records only through 2022 in this capture; the current eadministracio board is inaccessible to the local reader. `truncated=true` prevents claiming complete coverage.
- The general [Butlletí Oficial de la Província de Lleida](https://ebop.diputaciolleida.cat/) is a separate provincial gazette, not a dedicated Bellcaire board, and is excluded from capture. The municipal landing page also links to a separate contractor profile; that procurement service is outside this municipal-board capture. Both links may be useful for other research.

## Live capture (2026-12-06)

Ran `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python` with `municipio.anuncios_runner.update` and `manifest._output_dir` set to the supplied `evidence/` directory.

- Runner result: `status=ok`, 14 rows, 0 next-page clicks, `truncated=true`, all 14 records marked `pendiente`.
- Pages visited: municipal eadministracio board `/info.0` (redirect loop; not readable); e-TAULER listing API page `page=0` (one page reported); 14 edict detail endpoints; one document-info endpoint per row (14 total). The list API reported 14 entries and `totalPages=1`.
- Publication dates: all 14 explicit; range 2017-02-16 through 2022-08-30. End dates: 13 explicit, one absent. Categories/classifications: 14 present. Descriptions and original tags were carried where provided. Fourteen attachment links resolved through document-info records. No separate expediente values were exposed.
- The 14 e-TAULER records include employment, finance, rules, environment, and other subjects. No topic/date/category filtering is applied.
- Evidence files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; state has `complete=false`.

## Planning and other feeds

- The [municipal urban-planning transparency page](https://seu-e.cat/ca/web/bellcairedurgell/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) links to the Generalitat's RPUC and MUC. Those are official search/map portals but no reliable machine-readable municipality-specific project feed was verified, so `proyectos.enabled=false`. This is a planning-feed coverage gap, not an announcement-board exclusion.
- No separate public register of granted licences was verified; `licencias.enabled=false`. `schedule.enabled=false` and `geocode.jitter_missing=false`.

## Validation

- `python -m unittest municipio.test_bellcaire_d_urgell`: 2 tests passed. Tests cover a non-urbanism employment notice, preserved source classification and dates, stable source ID, and traversal of both pages in a two-page fixture.
- Live announcement update yielded 14 real public notices. The reader correctly records partial coverage because the newer eadministracio list is inaccessible. It does not claim that the municipal board is complete.
