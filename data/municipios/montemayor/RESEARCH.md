# Montemayor (14041): notices and public records

Capture reviewed on 2026-12-07 using public, read-only HTTP requests. Raw HTML responses, response metadata, `anuncios.jsonl`, and `anuncios_state.json` are in the job's `evidence/` directory.

## Notice sources

| Source | Public URL | Result |
|---|---|---|
| Official electronic notice board | https://montemayor.sedelectronica.es/board/ | HTTP 200, 413-byte tenant-selection page titled “Sede Electrónica Indeterminada”; it contains no notice rows and does not confirm an empty board. |
| Municipal link labelled “Sede electrónica” | https://montemayor.es/sede | Redirects to https://sede.eprinsa.es/montemay. This is a JavaScript shell with no notice list in the response. |
| Official Participation page | https://montemayor.es/ciudadano/participacion-ciudadana/ | HTTP 200, one page, three listed notices; this is the accessible official notice mirror. No next-page link was exposed. |

The Participation page yielded 3 notices: the *Plan Anual Normativo 2025* and two ordinance notices. The latter are non-urbanism normative notices. The source supplies an official announcement URL, “Publicación” documents, and item-level BOP links where available. The two EPRINSA signature URLs explicitly contain insertion timestamps on 2021-05-05, stored as `fecha_publicacion: 2021-05-05`. The annual-plan listing has no explicit publication date. The page does not provide a separate original category or procedure field, so neither is inferred.

The displayed BOP links are preserved as attachments to the municipal listings. The general BOP Córdoba archive is not crawled as a municipal board, and independent procurement feeds are outside this capture. The municipal site's old `/tablon` link redirects to a 2016 temporary-employment article, not a current board or archive. No other public municipal board archive was found in the official page navigation. The available mirror therefore cannot establish complete board coverage; `truncated` is true and the live board capture is **blocked/incomplete** until the authority restores the board route or exposes another reliable public archive.

Capture result: 3 records, 0 pagination requests, 2 explicit publication dates, `complete: false`. All rows remain pending classification in the shared pipeline. Source page and board response evidence files are `participacion-ciudadana.html`, `municipal-sede-redirect.html`, and `sede-board-response.html`, with `.meta.json` response records.

## Planning and other feeds

The official [municipal documents page](https://montemayor.es/ayuntamiento/ayuntamiento-documentosmy/) exposes applications and regulations, not a current planning/project register. No reliable public planning feed with current projects or urban-planning notices was verified, so `proyectos.enabled` is false. Licences and schedules are disabled. The official page may be useful for static rules and applications, but these are not treated as a project feed.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montemayor` passes 2 tests, including a non-urbanism ordinance and pagination across two mocked official pages. The live capture was run with `municipio.anuncios_runner.update` and `manifest._output_dir` set to the supplied evidence directory; it wrote 3 rows and state `complete: false` because the official board endpoint is unavailable.
