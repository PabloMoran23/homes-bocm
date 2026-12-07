# Campdevànol — INE 17036

## Official notice sources

- [Municipal transparency notice-board page](https://seu-e.cat/ca/web/campdevanol/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) identifies the “Tauler d'edictes i anuncis” and links its AOC e-TAULER service. Its page is a transparency entry and does not render the complete list in server HTML.
- [AOC e-TAULER for Ajuntament de Campdevànol](https://tauler.seu-e.cat/?idEns=1703660009) is the dedicated municipal board and public archive. Its public API identifies the entity as Ajuntament de Campdevànol (`1703660009`, `amagarHistoric: false`). The paged listing endpoint is `https://tauler.seu-e.cat/api/edictes`; the public RSS feed is `https://tauler.seu-e.cat/api/rss?ens=1703660009&locale=ca&page=1`.
- The legacy municipal seat at [campdevanol.eadministracio.cat/info](https://campdevanol.eadministracio.cat/info) returned HTTP 200 but explicitly said the seat was temporarily inactive. The AOC e-TAULER is an accessible, dedicated official alternative, so this is not a capture gap.
- The AOC notice detail and signed-evidence endpoints provide the primary record, classifications and attachment identifiers. The adapter retains the stable detail/evidence URLs, original classification values, and the published expediente/filename from evidence XML. Document downloads are provided by AOC as signed URLs; those direct download URLs can expire, while the notice and evidence URLs remain stable.

The legacy `seu-e.cat` transparency page has a linked older EACAT e-TAULER route, but the live route redirected to the EACAT public-home shell instead of a public notice archive. The current dedicated `tauler.seu-e.cat` board is directly readable and exposes both current and historic records. The general BOP de Girona and a separate procurement service were not included: they are not the municipal board or its dedicated archive.

## Live capture

Verified 2026-12-06 local time. `municipio.anuncios_runner.update` ran with `manifest._output_dir` set to this job's `evidence/` directory. It returned `status: ok`, 219 rows, 9 pages visited, and `truncated: false`; `evidence/anuncios_state.json` records `complete: true`. The 9 pages held 25 records each except the final page. The archive contained 186 `HISTORIC` notices and 33 `ACTIU` notices (including 2 tagged `DESTACAT`); no category or date filters were applied.

- All 219 records have a publication date (ISO range `2016-08-24` through `2026-11-19`), original classifications, a stable municipal AOC ID, title, description, detail URL, and evidence URL.
- 201 records have a published withdrawal/end date. The other 18 have no such date in the API and remain blank.
- Evidence XML provided an expediente and original filename for all 219 records.
- All 219 records had at least one AOC document; the capture contains 405 attachment download links total (186 records with two, 33 with one).
- The source supplies document classifications such as `Matèries`, `Procedència`, and `Tipus de Document`; the complete original values are preserved. No separate procedure field is exposed, so it remains empty rather than being inferred from a classification.

All captured notices remain `clase: pendiente` for subsequent pipeline classification. Nothing was filtered by topic, original classification, or date.

## Planning and other feeds

- [Municipal POUM page](https://campdevanol.cat/poum/) provides the official current municipal urban-planning plan and its documents. The adapter emits the POUM as the normal project feed, without inventing a date or coordinates. A live adapter capture wrote one record to `evidence/proyectos.jsonl`.
- The linked [POUM urbanistic norms PDF](https://campdevanol.cat/wp-content/uploads/2022/07/TR_NORMES-URBANISTIQUES.pdf) is a plan document, not a current inventory of individual development projects. No project-specific geometry was verified; `publication_ready` is false and all geometry fields are null.
- Licences and schedule are disabled because no public reliable register/feed was verified. `geocode.jitter_missing` is false.

## Validation and local evidence

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_campdevanol`: 3 tests passed. Tests cover a non-urbanism employment notice, stable source fields and dates, multiple pages, deduplication, and a page cap reported as truncation.
- Announcement capture: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Planning record: `evidence/proyectos.jsonl`.
