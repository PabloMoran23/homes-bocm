# Ampuero municipal capture research

## Official sources and scope

- Official municipal seat and notice board: [https://ampuero.sedelectronica.es/info.0](https://ampuero.sedelectronica.es/info.0) and [https://ampuero.sedelectronica.es/board/](https://ampuero.sedelectronica.es/board/). The seat identifies this as its public “Tablón de anuncios” and offers “Más publicaciones”. The board is Gestiona, so the manifest enables `municipio.gestiona_board` directly with the official board URL.
- Municipal website: [https://ampuero.es/](https://ampuero.es/) links to the seat. The checked municipal pages include [Ayuntamiento](https://ampuero.es/ayuntamiento-de-ampuero/) and [restauración fluvial del río Asón](https://ampuero.es/proyecto-de-restauracion-fluvial/), but do not expose a general official notice list or planning inventory.
- The seat also links to the Perfil de contratante. That is a separate procurement service, so it is not treated as a second municipal notice board. The general [Boletín Oficial de Cantabria](https://boc.cantabria.es/) is not a dedicated Ampuero issue archive and is outside this municipal capture. Its municipal notices remain useful cross-references, but are not incorporated as a general BOC feed.

## Live notice capture

Ran `municipio.anuncios_runner.update` with the loaded Ampuero manifest and `_output_dir` set to the requested `evidence/` directory. The shared Gestiona reader returned `status: ok`, `rows: 24`, `clicks: 2`, `truncated: false`, and wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. This represents the initial board response and two successive “Más publicaciones” requests (three list batches visited). The reader reports the board complete; no page or request failed and its 60-click cap was not reached.

Captured source metadata, without classification filtering:

- Publication dates were present on all 24 records, from `2016-12-13` through `2026-12-04`; the end date was not given for any record.
- Original categories: Órganos de gobierno (10), Anuncios (8), Empleo Público (5), Bandos (1).
- Original procedures include Selecciones de Personal y Provisiones de Puestos (5), Delegaciones y Avocaciones de Competencias (5), Órganos Colegiados (3), Actividades o Cursos (2), Corporación y Cargos Públicos (2), and seven other procedure labels represented once each.
- Captured titles, source preview URLs, expediente, category, procedure, descriptions, publication dates and stable Gestiona document IDs where exposed. All captures remain `pendiente` for shared downstream classification. There are no explicit end dates in the captured board rows.

The listed records include non-urbanism material (employment calls, a band, activities and council notices); none were excluded by subject. The public board page has no separate archive link or documented date/category filters. Its reader-visible listing was exhausted successfully. This confirms completeness of the currently exposed board, not a historical archive of expired notices. No expired-notice archive was found in the seat pages reviewed.

## Planning and licences

`proyectos.enabled: false`: no reliable public municipal planning feed or current planning register was found. The municipal river restoration page is project communications, not a planning instrument inventory. A 2019 survey PDF titled “Plan Especial Instalaciones Deportivas” is an old public consultation document, not a maintained feed. Coverage of planning instruments is therefore unavailable through a verified municipal inventory; relevant public notices appearing on the official board are still captured with all other notices.

`licencias.enabled: false`: public application forms and declarations do not establish a public register of granted licences. No reliable register was verified. Schedule capture is disabled and missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ampuero` passes. The deterministic parser test verifies traversal of a second page and retention of a non-urbanism notice.
