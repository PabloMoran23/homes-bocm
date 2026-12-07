# Boal source research

Research and live capture performed 2026-12-06. All captures use public read-only HTTP requests.

## Municipal notices

The municipal employment information page links to both the [old notice board](https://www.sedeelectronica.boal.es/action/infopublica?method=enter#l2071) and the [new electronic notice board](https://boal.sedelectronica.es/board/). The official site describes the electronic board as the place for official information, and the municipal notice page links both versions.

The new board uses Gestiona. The adapter uses the shared `municipio.gestiona_board.read_board` reader, which follows its Wicket “Mostrar más” pagination without filtering by category or subject. On 2026-12-06 the live reader visited the initial page and one AJAX continuation (2 responses, 1 pagination click), returned 19 notices, and reported the new board itself complete (`truncated=false`). All 19 records had a documented publication date. Available dates were 2026-04-26, 2026-07-26, 2026-10-08, 2026-10-26, 2026-11-03, 2026-11-19, 2026-11-24, 2026-11-25, 2026-11-27, and 2026-12-04. The captured source categories were Órganos de gobierno (9), Empleo Público (4), Anuncios (3), and Presupuesto (3). Original procedure labels, expediente values, and preview-document links are retained when exposed.

The old board link is an additional official source. Its host timed out during public read-only access (connect timeout); no content could be captured or verified. The adapter tries it on every read and marks the combined result `truncated=true` if it remains inaccessible or its page cannot be parsed. The local runner capture therefore contains the 19 notices from the new board and correctly records incomplete combined coverage. This is the only identified notice-board gap. The site’s “old” link is included for ongoing retry; no unrelated provincial gazette or procurement feed is included.

The municipal page establishing these official links is [Selección de personal y provisión de puestos](https://www.boal.es/seleccion-de-personal-y-provision-de-puestos). A separate [official employment page](https://www.boal.es/empleo-publico) also points readers to the electronic board as the source of official information.

## Planning output

Boal’s [Normativa urbanística page](https://www.boal.es/normativa-urbanistica) links directly to the Principality’s [Registro de Planeamiento y Gestión Urbanística](https://www54.asturias.es/rpgur/action/publico/welcome). This is a verified official planning feed, so `proyectos.enabled` remains true. The adapter selects Boal by the registry’s municipal concejo identifier `7`, follows every record in the unfiltered registry result, and opens each record page for its published metadata and BOPA document links.

The live planning capture visited the registry landing page, the Boal result list, and all 13 linked instrument details (15 successful HTML responses total). It returned 13 instruments; all 13 were marked “Vigente” by the registry. The result includes the source category (General or Desarrollo), registry expediente, source status, stable registry ID, official record URL, documented BOPA publication date when present, and linked BOPA documents when exposed. The captured publication dates span 1997-06-11 through 2024-06-20. Records are provided as a document inventory without inferred geometry or publication readiness. The scope is limited to the registry entries and does not claim to include unpublished municipal planning files.

## Evidence and validation

- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: required live `municipio.anuncios_runner.update` capture with `manifest._output_dir` set to `evidence/`; 19 notices, 1 pagination click, `complete=false` because the old board timed out.
- `evidence/boal-board-page-1.html`, `evidence/boal-board-response-1.html`, and `evidence/boal-board-response-2.html`: public responses from the new board’s initial page and pagination request.
- `evidence/proyectos.jsonl`: live 13-record planning-registry capture.
- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_boal` (4 tests passed, including notice pagination and the non-urbanism board content parser).

Licences and schedules remain disabled. No coordinates or dates have been inferred.
