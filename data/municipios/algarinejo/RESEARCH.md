# Algarinejo: official source research

Research and live capture: 2026-12-06.

## Municipal notices

- The official municipal website’s [Tablón de Anuncios link](https://algarinejo.es/ayuntamiento/) points to the municipal sede’s [official electronic notice board](https://algarinejo.sedelectronica.es/board/). The [sede home](https://algarinejo.sedelectronica.es/info.0) also presents recent entries from this board. These are one Gestiona source, not separate feeds.
- The board is configured at `https://algarinejo.sedelectronica.es/board/` with the shared `municipio.gestiona_board` reader. It preserves the published title, expediente, procedure, category, description, publication date, document preview URL and stable source/document ID. No subject filter is used.
- The board UI offers “Mostrar más” when additional rows are exposed. A live read on 2026-12-06 reached the end of the currently exposed list without a paging click or reader error. It returned 7 notices (`complete: true`): six in the published category “Anuncios” and one in “Ordenanzas y reglamentos”. Captured procedures include “Liquidación”, “Certificados o Informes”, “Procedimiento Genérico” and “Disposiciones Normativas (Aprobación, Modificación o Derogación)”. Explicit publication dates ranged from 2021-08-25 to 2026-11-26. No end dates were exposed for these entries.
- The live records include non-urbanism matters, including a declaration of heirs, candidates for a jury list, and a municipal water, waste and sewerage tax roll. All seven rows and the runner state are preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- No separate public historical archive for the municipal notice board was offered by the official links checked. The home page’s board widget is a recent-items view, while `/board/` is the full exposed list and reader entry point. The “Archivo” item in the sede’s procedure catalogue is not presented as a notice archive. The municipal website’s general news/“Anuncios” section is not identified as a second official notice board.
- The [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) is a general provincial gazette. It carries Algarinejo notices, but is outside this municipal capture scope; the municipality does not expose a dedicated Algarinejo issue archive there. The municipality’s [contractor profile](https://algarinejo.es/ayuntamiento/perfil-del-contratante/) links to the electronic contracting service, which is an independent procurement service and is not included as a notice-board feed.

## Planning and other feeds

- The municipal [Plan de ordenación urbana page](https://algarinejo.es/ayuntamiento/plan-de-ordenacion-urbana/) provides a single 52.6 KB file titled “PLAN DE ORDENACIÓN URBANA DE ALGARINEJO (de Prueba)”; it is explicitly marked as a test document, so it does not establish a reliable planning feed or verified plan inventory.
- The linked [transparency section](https://algarinejo.sedelectronica.es/transparency/152e7ccd-e71b-40d6-bafa-5770069c2627/) lists “7.1. Planeamiento urbanístico (0)” and “7.3. Normativa urbanística (0)”. Since no reliable planning feed was verified, `proyectos.enabled` is false with the reason recorded in the manifest. No project rows are mixed into notice capture.
- `licencias.enabled` and `schedule.enabled` remain false. Missing coordinates are not jittered.

## Validation and capture

- `python -m unittest municipio.test_algarinejo` using the requested batch virtualenv passed 2 tests. They cover a non-urbanism notice, preservation of original procedure/category/date and multi-page Wicket results with duplicate removal.
- `municipio.anuncios_runner.update` was run live with `manifest._output_dir` set to this directory. Result: `status=ok`, `rows=7`, `clicks=0`, `truncated=false`; state records `complete=true`.
