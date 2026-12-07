# Montornès del Vallès — INE 08136

## Official sources

- Municipal **Anuncis / Edictes** landing page: https://www.montornes.cat/ajuntament/anuncis-edictes . It describes e-Tauler as the certified electronic edict service and links to `/url_etauler`.
- Official e-Tauler: https://tauler.seu-e.cat/inici?idEns=813630008 . The municipal redirect resolves to this AOC-hosted board; the authority ID returned by its public API is `813630008` and names Ajuntament de Montornès del Vallès.
- Public list API: `https://tauler.seu-e.cat/api/edictes?page={0..242}&ens=813630008&locale=ca`; public record details use `https://tauler.seu-e.cat/api/edictes/{id_edicte}?ens=813630008&locale=ca`.
- Official transparency mirror also links to the same e-Tauler: https://seu-e.cat/ca/web/montornesdelvalles/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis . This mirror has no separate notice list to union.
- Official municipal **Projectes municipals** archive: https://www.montornes.cat/ajuntament/accions-de-govern/projectes-municipals?lang=ca . This is a separate nine-page archive of named municipal project records and is retained as normal project output.
- The municipal information page separately describes the BOE Tauler Edictal Únic for unserved notifications: https://www.montornes.cat/seu_electronica/informacio-municipal/tauler-edictal-unic-teu . It points to the national BOE notification service, not a second municipal archive/list. General BOPB searches and the standalone procurement profile were not treated as municipal board feeds.

## Notice capture

Live `municipio.anuncios_runner.update` completed against the public AOC API on 2026-12-06 UTC. It visited pages 0 through 242 (243 list requests, 242 transitions), returned 2,429 unique records, and wrote the snapshot to `evidence/anuncios.jsonl`; `evidence/anuncios_state.json` says `complete: true`, `clicks: 242`, `rows: 2429`. The final page includes archive entries, confirming that the API's default unfiltered list covers the exposed historical archive as well as current items. The snapshot contained 76 `ACTIU`, 2,353 `HISTORIC`, and one `DESTACAT` status tag (one record may carry more than one tag).

The API reported explicit publication dates for all 2,429 notices, spanning 2018-02-01 through 2026-12-03. It reported withdrawal/end dates for 2,414. Subjects are not filtered: for example, the non-urbanism item “CONCESSIO AJUTS PER ACTIVITATS EXTRAESCOLARS 2026-2027” is retained with its source subject `Ensenyament`. Source `Matèries` categories are preserved as `categoria`; all original classifications and status tags are also kept. The AOC `Procedència` classification names the responsible area, not a procedure, so it is preserved verbatim in `categorias_originales` and not mislabeled as `procedimiento`. The listing API does not expose expediente numbers, attachment URLs, or references; these fields remain empty rather than being inferred. Each notice links to its public AOC detail page.

All 243 pages were returned and parsed without a gap; the current board capture is not truncated. The reader marks the result truncated if a page fails, a record is malformed, the page count is inconsistent, or the safety cap is reached. The BOE TEU is an individual notification lookup rather than an exposed municipal list; it is recorded as a separate official service and is not conflated with the e-Tauler archive.

## Project feed

The municipal project archive exposes `pag=1..9`. The adapter read all nine pages and emitted 178 unique project-page links to `evidence/proyectos.jsonl`. The index does not publish per-record approval/publication dates or geometry, so those values stay null and `publication_ready` is false. This feed is a municipal project listing, not a substitute for notices; its entries do not replace the complete e-Tauler capture. No granted-licence register was verified. Scheduled ingestion remains disabled and missing-coordinate jitter is disabled.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montornes_del_valles`: 4 tests passed, including a non-urbanism notice, multi-page pagination, deduplication, and truncation on a failed page.
- Live notice capture: 2,429 rows, all 243 pages complete.
- Live project archive capture: 178 rows across nine pages.
