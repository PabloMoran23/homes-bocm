# Calders — INE 08034

## Official notice sources

- [Municipal Anuncis / Edictes page](https://www.calders.cat/ajuntament/anuncis-edictes) identifies the Consorci AOC e-Tauler as the certified publication service and links to the board. It also documents what board the municipality considers official.
- [Official Calders e-Tauler](https://tauler.seu.cat/inici.do?idens=803480001) serves the municipality's current notices and public archive. Its public API is `https://tauler.seu-e.cat/api/edictes`; list pages are requested with `page`, `size`, `sort`, `ens=803480001`, and `locale=ca`. The API returns both `ACTIU` and `HISTORIC` records without filtering by subject. Detail pages expose descriptions, original classifications, explicit dates, evidence references, amendments, and attachments.
- [Calders electronic-seu notice board](https://calders.eadministracio.cat/board/) is a second municipal notice surface. It returned the explicit empty-table message “No s'han trobat elements”; the shared Gestiona reader confirmed the empty state. It was still included in each union capture so later postings are picked up.
- The [seu-e transparency page for the municipal notice board](https://seu-e.cat/ca/web/calders/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) links to the same e-Tauler and corroborates the service, rather than exposing a separate notice collection.

The general BOP Barcelona and the separate contractor profile are useful municipal links, but are not dedicated municipal notice boards and are outside this capture. The municipal news/alerts feed is not an official notice-board archive and is not merged into the notice dataset.

## Live capture — 2026-12-06

Ran `municipio.anuncios_runner.update` with the loaded manifest's `_output_dir` set to this workspace's `evidence/` directory.

- e-Tauler listing: **461/461 records** from five API listing pages (`page=0` through `page=4`, `size=100`); all detail records were fetched. The API reports 44 active and 417 historical records. Capture retained their original state tags and all listed categories without topic/date filters.
- Notice metadata: all 461 have title, description, publication date, and original classification. Publication dates range from **2018-11-07** to **2026-11-25**. Explicit end/withdrawal dates are present for 424 records. The remaining records retain a null end date. The source does not expose a distinct expediente/procedure value in the retrieved notice detail schema; these fields remain empty rather than inferred.
- Attachments/evidence: notice detail APIs were read for all 461 entries. Available evidence and attachment references are retained with each notice; attachment metadata URLs are stable public API links and the current signed download URLs are also retained when supplied. Notice IDs use the stable e-Tauler source and `id_edicte` (`etauler-calders-<id>`).
- The electronic-seu/Gestiona list was visited once and explicitly confirmed empty. It had zero additional records. Runner result was `status=ok`, `rows=461`, `truncated=false`; `anuncios_state.json` says `complete: true`.
- Local evidence output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The separate plan capture is `evidence/proyectos.jsonl`.

The e-Tauler list and detail pages are the full public active/archive interface exposed for Calders. No page cap, repeated-page condition, inaccessible board, or intermediate API failure occurred in this run. The signed attachment download URLs are short-lived links minted by the source; their stable notice detail and attachment metadata API URLs are also recorded.

## Planning and other outputs

- The municipal [POUM page](https://www.calders.cat/ajuntament/plans-campanyes-i-programes/-plans-dordenacio-urbanistica-municipal-poum.html) links directly to the official 15.1 MB [POUM document](https://www.calders.cat/media/repository/plans_i_campanyes/POUM/POUM.pdf). This is a verified current planning instrument and is kept as one project record separate from announcement ingestion. The record has no invented approval/publication date or coordinates, and `publication_ready` is false because no verified feature geometry was found.
- The official site returned HTTP 200 on 2026-12-06 when read with TLS certificate verification disabled; normal certificate verification failed because its certificate had expired. The fallback is limited to this public POUM page. The e-Tauler and electronic-seu boards were read with normal certificate verification.
- No reliable public register of granted licences was identified, so `licencias.enabled` is false. `schedule.enabled` is false. Missing geometry is not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_calders`: **3 tests passed**.
- Coverage includes a non-urbanism employment notice, two-page retrieval and metadata normalization, and the official POUM document link.
- Live announcement capture: `status=ok`, 461 notices, complete. Live POUM extraction: `status=ok`, one project, no geometry, `publication_ready=false`.
