# Sierra Engarcerán source research

## Official notices

- Primary and dedicated municipal source: [Gestiona notice board](https://sierraengarceran.sedelectronica.es/board/). The municipal e-office homepage is [Sede Electrònica Sierra-Engarcerán](https://sierraengarceran.sedelectronica.es/info.0).
- The full board was read with the shared Gestiona reader: the initial listing plus one `Mostrar más` AJAX page, 12 unique document records total. The reader returned `truncated=false`; no loop, cap, or failed page was observed. No separate official archive listing was exposed by the board during capture.
- Captured output is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. Capture state: complete, 12 rows, one AJAX click. All are pending classification. Original categories: `Anuncis` (5), `Ordenances i reglaments` (4), `Pressupost` (2), and `Edictes` (1). Published dates explicitly displayed: 2026-11-30 (10), 2026-12-01 (1), 2026-12-03 (1). Each row includes a document preview URL, title, expediente, procedure, category, description and publication date as supplied by the board. The source docs include the non-urbanism Juez de Paz notice and multiple ordinances/budget notices.
- The board notices sometimes refer to publication in BOP Castellón, but the general provincial gazette is not a municipal board feed and is outside this capture. No separate procurement service was added.

## Planning coverage

- The official municipal website is [sierraengarceran.es](https://www.sierraengarceran.es/); source documents for the general plan are publicly indexed, including the [PGOU informative memorandum](https://www.sierraengarceran.es/sites/105/files/2018-02/01_-_memoria_informativa.pdf) and [PGOU normative memorandum](https://www.sierraengarceran.es/sites/105/files/2018-02/03_-_memoria_normativa.pdf). Direct read of the official municipal website returned HTTP 403 in this run, preventing validation of a current planning feed and extraction of its current records.
- The [MIVAU municipal planning inventory](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf) lists Sierra Engarcerán (INE 12105) with a Plan General dated 2009, but this is a reference inventory rather than an accessible current municipal feed. The official Generalitat has an [open-data zoning dataset](https://dadesobertes.gva.es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-zonificacion-urbanistica), but no verified municipality-specific extract/feed was established for this capture.
- Accordingly `proyectos.enabled=false`: there is no verified, accessible reliable planning feed to ingest. Licenses and schedule are disabled; no coordinates are inferred. `geocode.jitter_missing=false`.

## Validation

- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sierra_engarceran` (3 tests passed), covering a non-urbanism notice, stable deduplication, and following a second board page.
- Live capture: `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`; result `status=ok`, `rows=12`, `clicks=1`, `truncated=false`.
