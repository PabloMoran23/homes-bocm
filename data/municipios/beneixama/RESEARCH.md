# Beneixama: research and capture coverage

## Official notice sources

- The municipal website's **Tablón de Anuncios** link points to the official esPublico Gestiona board: [https://www.beneixama.es/](https://www.beneixama.es/) → [https://beneixama.sedelectronica.es/board/](https://beneixama.sedelectronica.es/board/).
- The same board is linked as **Tablón de anuncios** from the [electronic-sede home page](https://beneixama.sedelectronica.es/). It is one source, not a second feed.
- The board exposes the current list and document preview URLs. The verified first page contained 15 notices and no “Mostrar más”/pagination control. The shared Gestiona reader made one board request (`clicks=0`); the read completed with `truncated=false`.
- No separate public historical notice-board archive was exposed from the municipal website or the board during this review. The board capture therefore covers the public list as currently exposed, not withdrawn/historical items.
- The [Diputación Alicante BOP consultation](https://sede.diputacionalicante.es/ca/consultes-bop/) is the general provincial gazette service; it is useful for researching municipal publications but is not a dedicated Beneixama board or municipal issue archive. It is not merged into this capture. The municipal board itself includes notices whose titles mention BOP.
- The [Diputación-hosted Beneixama municipal site](https://beneixama.diputacionalicante.es/) has municipal news and subject-category pages, including [Obras y Urbanismo](https://beneixama.diputacionalicante.es/servicios/beneixarxa/agenda-21/obras-y-urbanismo/). The municipal site's explicit Tablón link resolves to Gestiona; these news/category pages are not presented as a second official notice board or a mirror of its complete record list.
- The municipal site links the [Perfil del Contratante](https://www.beneixama.es/) as a separate procurement service. It is not part of this municipal board capture.

## Live capture and metadata

Ran `municipio.anuncios_runner.update` with the manifest's `anuncios.enabled=true`, the official board URL, and `manifest._output_dir` set to the absolute workspace `evidence/` directory. Result: `status=ok`, 15 rows, 0 pagination clicks, `truncated=false`; all 15 are marked `clase=pendiente` by the shared pipeline. The fetched board HTML is preserved at `evidence/beneixama-board-source.html`; generated rows/state are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

All 15 rows have an official source/document preview URL, title, explicit publication date, expediente, procedure, original category and description. Dates range from **2026-10-07** to **2026-12-04**; no end dates were present. The live list contained eight “Anuncios”, six “Ordenanzas y reglamentos” and one “Órganos de gobierno” entries. Examples include the non-urbanism “Anuncio aprobación definitiva Reglamento de Teletrabajo del personal del Ayuntamiento de Beneixama” (category “Ordenanzas y reglamentos”, procedure “Disposiciones Normativas”, published 2026-11-18) and BOP-related notices. No employment notice was present in the exposed list. The reader retains the official preview-document link; the public list did not expose separate attachment URLs in its rows.

## Planning and other coverage

- No reliable, current official planning/project feed was found. The municipal site has historic plan documents, for example the [Plan de Reforma Interior for UE 5 and 6](https://www.beneixama.es/wp-content/uploads/2014/08/PLAN-DE-REFORMA-INTERIOR.pdf), and individual urbanism notices, but these do not form a verified current inventory. Accordingly `proyectos.enabled=false`.
- No exhaustive public granted-licence register was verified; `licencias.enabled=false`. `schedule.enabled=false` and `geocode.jitter_missing=false`.
- This capture does not claim coverage of the general BOP/DOGV, general procurement, transparency datasets, withdrawn board items, or ordinary municipal news. The provincial BOP is outside scope absent a dedicated Beneixama board/archive. No source was filtered by topic, category, or date.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_beneixama` passed (2 tests). Tests exercise an arbitrary non-urbanism notice and a two-page shared-reader capture with deduplication.
