# Amer — INE 17007

## Municipal notice sources

- [Amer municipal site](https://amer.cat/) links directly to the municipal **Tauler d'anuncis** and to a separate BOP Girona publications page.
- [Municipal eTauler landing page](https://amer.cat/seu-electronica-3/etauler/) identifies the eTauler as an external service. Its link resolves to [AOC eTauler for Ajuntament d'Amer](https://tauler.seu-e.cat/inici?idEns=1700780001), entity `1700780001`.
- The AOC frontend uses the public JSON list endpoint `https://tauler.seu-e.cat/api/edictes?ens=1700780001&locale=ca&page={page}&size=100`. The adapter reads every page with no keyword, category, or date filters. The result includes active and historic entries; on this capture the API reported 751 notices in 8 pages (100 per page except the last). The separate `tags` metadata reported 19 `ACTIU`, 732 `HISTORIC`, and one `DESTACAT` occurrence (the featured tag overlaps a status).
- The [Amer transparency portal](https://seu-e.cat/ca/web/amer/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) also links “Tauler d'edictes i anuncis”; its listing is the same official municipal eTauler service, not a separate source to union.
- [Edictes on the municipal website](https://amer.cat/seu-electronica-3/edictes/) and [BOP Girona publications](https://amer.cat/) provide useful municipal gazette references. They are a view into the general provincial gazette, not a dedicated municipal issue archive/board, and are not included as a separate feed. The separate [Public procurement profile](https://contractaciopublica.cat/) is also outside this municipal-board capture.

## Live capture

Captured 2026-12-06 through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to the supplied `evidence/` directory. Result: `status=ok`, 751 rows, 7 transitions between 8 list pages, `truncated=false`, `complete=true`; all 751 IDs were unique. List page 0 through page 7 were preserved as `evidence/amer-etauler-page-000.json` through `evidence/amer-etauler-page-007.json`; normalized output and state are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

Publication dates explicitly supplied by the source range from `2018-12-19` to `2026-12-04`. The capture retains each record's source `data_publicacio`, `data_retirada`, title, description, categories, original classifications, `tags`, source document identifier, and official detail URL. An expediente is extracted only when explicitly written as `Expedient: ...` in the description. The API list response does not return attachment URLs; records point to the official detail page, where the source exposes its documents and attachments. Dates are passed through as supplied, including unusual source date ordering, without correction or inference.

## Planning output

The official [Projectes Aprovats Definitivament](https://seu-e.cat/ca/web/amer/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/projectes-aprovats-definitivament-198) page publishes named municipal project records and official linked documents. A live read exported 15 document-linked entries to `evidence/proyectos.jsonl`. This is a verifiable planning/project feed, so `proyectos.enabled=true`; the adapter exports records from that page separately from notices. It supplies no project geometry or reliably stated approval dates in each record. Those values remain null and `publication_ready=false`. The linked [Planejament urbanístic](https://seu-e.cat/ca/web/amer/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) item points onward to the Generalitat's RPUC and MUC map/register services; no municipal project geometry is inferred from them.

Licences remain disabled because no public granted-licence register was verified. Schedule is disabled and `geocode.jitter_missing=false`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_amer`: 5 tests passed, including a non-urbanism notice, multi-page pagination, deduplication, partial-page failure, and official project-list parsing.
- Live notice capture: complete, 751 records, 8 source pages, dates/metadata summarized above.
