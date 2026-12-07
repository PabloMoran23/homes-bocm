# Vilobí d'Onyar — INE 17233

## Official notice sources

- Municipal e-Tauler: https://tauler.seu-e.cat/inici?idEns=1723330008 (canonical redirect: https://tauler.seu-e.cat/inici?idEns=1723330008). The municipal transparency portal links its “Tauler d'edictes i anuncis” directly to this AOC-hosted board: https://seu-e.cat/ca/web/vilobidonyar/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis
- Municipal electronic-seu landing page: https://seu-e.cat/es/web/vilobidonyar/seu-electronica
- Official public API used for the board and its archive: `https://tauler.seu-e.cat/api/edictes?page=N&ens=1723330008&locale=ca`. `/api/ens/1723330008` identifies the institution as Ajuntament de Vilobí d'Onyar; `/api/classificacions?ens=1723330008&locale=ca` exposes the category vocabulary. No category/date filters are sent. The listing endpoint supplies all notice titles, descriptions, categories, IDs and explicit publication and withdrawal dates. Notice links point to the official API detail URL.

The municipal board includes historic notices, so historic/retired records are included alongside current records. The municipal transparency page also links to the general Perfil de contractant. That independent procurement service and the general BOP de Girona are not captured because they are not the municipal notice board or its dedicated archive. They are useful additional official publication channels, but their absence does not make this board capture incomplete.

## Live capture and coverage

Live anonymous read on 2026-12-05 through `municipio.anuncios_runner.update`, with `_output_dir` set to the workspace `evidence/` directory. The capture visited listing pages 1 through 95 (94 continuation pages); pages 1–93 returned 10 records each, page 94 returned 2, and page 95 returned none. The API reports `totalEdictes: 942`, while only 932 distinct notice IDs were returned. The reader therefore reports `truncated: true` and state `complete: false`; it does not claim the archive is complete. A second live capture reproduced 932 IDs and the same page/count mismatch. No alternative public archive endpoint was exposed by the municipal link or the public e-Tauler app. The discrepancy is a verifiable partial-coverage gap in the current official endpoint.

Captured 932 notices, all with unique stable IDs formed from the official e-Tauler notice ID. 928 carried the `HISTORIC` tag and 4 `ACTIU`. All 932 had a publication date and description; 929 had a withdrawal date. Dates were returned as ISO calendar dates and preserved as `YYYY-MM-DD`; publication dates range from 2017-01-12 through 2026-11-13. All 932 had source category metadata; 5 descriptions contained an identifiable expediente/file token. The listing does not expose a distinct procedure field or attachment URLs, so these are left empty rather than inferred. There were no date or subject filters.

Capture evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The state records 932 rows, 94 clicks and `complete: false`.

## Planning and other feeds

The municipal transparency index links planning information, the municipal planning regulations page, “Projectes d'obra” and a mobility study: https://seu-e.cat/ca/web/vilobidonyar/govern-obert-i-transparencia/accio-de-govern-i-normativa These are information pages and individual highlighted materials, not a verified, reliable inventory/feed of planning projects. `proyectos.enabled` is therefore false. No granted-licence register was verified; `licencias.enabled` is false. Scheduling is disabled and missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vilobi_d_onyar` passes 2 tests, including a non-urbanism employment notice and multi-page deduplication. The live runner returned `status: ok`, 932 notices and the documented partial-archive flag.
