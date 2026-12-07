# Sant Mateu (12100)

## Official notice sources

- **Active municipal notice board:** [https://santmateu.sedelectronica.es/board/](https://santmateu.sedelectronica.es/board/), the Ajuntament's official Gestiona electronic notice board. The municipal website links to this e-office; its home page renders a short recent-notices sample and a “Més publicacions” control, while `/board/` exposes the paginated full active list. The shared Gestiona reader follows the session-backed “Mostrar más” AJAX pagination without subject, category, or date filtering. This includes notices about elections, traffic, budget changes, population registration and all other published subjects.
- The site presents each notice at an official `preview-document` URL. Those document links are carried in capture records. No separate public historical/archive list was exposed from the board page; the notice board is the source of currently exposed notices. `?page=N` is not a supported pagination method on Gestiona.
- The general [Boletín Oficial de la Provincia de Castellón](https://bop.dipcas.es/PortalBOP/informacion/) is a separate provincial gazette, not a dedicated Sant Mateu archive, and is outside this municipal capture. The e-office notice titled “ANUNCIO BOP MODIFICACION DE CREDITOS” is included because it is actually posted on the municipal board. The general procurement profile is likewise separate from the board capture.

## Planning source and output

- The municipal website publishes **Modificació puntual nº 5 Sant Mateu** at [https://santmateu.com/modificacio-puntual-no-5/](https://santmateu.com/modificacio-puntual-no-5/) with seven linked official documents: the plan, environmental assessment initiation, decree 2022-0224, consultation response, technical report, approval certificate and DOGV environmental notice. The adapter emits this single verified planning record and preserves its attachment URLs. The source page does not provide an explicit publication date for the inventory record; no date is assigned.
- This page establishes a useful municipal planning record but does not function as a complete index of planning cases. No reliable comprehensive municipal planning feed or public case register was found. The normal project output is retained for the verified record and must be treated as partial.
- No public register of granted construction/activity licences was verified. `licencias.enabled` is false. No execution schedule feed was verified, so `schedule.enabled` is false.

## Live capture

Evidence is saved under `evidence/`. The live capture ran through `municipio.anuncios_runner.update` with the manifest output directory pointed at that folder. It visited **one initial board page and three AJAX pages** and captured **34 notices**. The runner state reports `complete: true` and `truncated: false`. All 34 records had a source publication date, ranging from **2015-11-24 to 2026-12-05**. Captured original categories are `Anuncis`, `Pressupost`, `Urbanisme`, and `Ordenances i reglaments`; 14 distinct procedures were present. Records retain the source title, expediente, procedure, category, description when present, publication date, and official preview-document URL. No dates were inferred.

The seven documents on the planning page were verified and retained as links in the planning record. The saved `anuncios.jsonl` and `anuncios_state.json` are the runner's output. `board-page-001.html` through `board-page-004.html`, `board-pages.json`, and `planning-page.html` preserve the board pages, pagination URLs, and planning source HTML. The board exposes only its current published list; no separate public archive was found, so this capture does not claim historical notices already removed from the board.
