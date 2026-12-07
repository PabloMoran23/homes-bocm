# Villanueva de la Jara: sources and capture

Research and live capture: **2026-12-06**.

## Municipal notices

- Official municipal Gestiona notice board: <https://villanuevadelajara.sedelectronica.es/board/>. It returned two notices on the single listing page. The shared `municipio.gestiona_board.read_board` reader reported `clicks=0`, `truncated=false`; the resulting capture state is complete. There was no visible “Mostrar más” control or archive link on the board.
- The board's `/info.0` page exposes the same two notice links. The official Ayuntamiento site points to the same board from its [Sede electrónica page](https://www.villanuevadelajara.es/sede-electronica/). The [Diputación de Cuenca municipal page](https://villanuevadelajara.dipucuenca.es/) also links to that same official board. These are entry points to the same feed, not separate feeds to union.
- The board listing included titles, expediente, procedure, original category, description, publication date, and document preview URLs. The live records were:
  - “Anuncio Tablón”, expediente `396/2026`, procedure “Licencias Urbanísticas”, category “Anuncios”, publication date `2026-11-16`, with a description of a public information process for the legalization of existing buildings and construction of a storage building and administrative area.
  - “RELACION DEFINITIVA DE CANDIDATOS A JURADO 2025-2026”, expediente “Mis Documentos”, procedure “Otros”, category “Anuncios”, publication date `2025-01-30`.
- The capture is at [`evidence/anuncios.jsonl`](../../../evidence/anuncios.jsonl), with state at [`evidence/anuncios_state.json`](../../../evidence/anuncios_state.json). Both records retain their official preview URL and Gestiona document UUID, and are pending downstream classification. No keyword, category, or date filtering was applied.
- No separate municipal gazette or public board archive was found in the official entry points inspected. The general provincial gazette and independent procurement service are not part of this municipal board capture. Procurement is not omitted from the board reader by category; any separate procurement feed would be outside the defined municipal notice board scope.

## Planning output

- The municipal website's “Plan de Ordenación Municipal” links to the official [POM transparency page](https://villanuevadelajara.sedelectronica.es/transparency/f24bfb9b-1c1f-401c-9da3-4afe26444051/). The live page exposes ten official POM document previews. The adapter captures this verified planning document list as one POM planning record with all ten document IDs, titles, and absolute preview URLs. The titles include POM notices and plan documents; the page does not provide explicit publication dates for these files, so dates are left absent.
- The local live project output is [`evidence/proyectos.jsonl`](../../../evidence/proyectos.jsonl). This source supports POM documentation coverage; it is not a comprehensive feed of all planned municipal works or georeferenced projects. No coordinates are inferred.
- Useful municipal entry point: [Plan de Ordenación Municipal link on the Ayuntamiento site](https://www.villanuevadelajara.es/). The POM documents' references to the BOP or DOCM concern publication of planning material; no general gazette crawl is included.

## Coverage and settings

- Notice pages visited: 1 listing page, 0 pagination requests; 2 notices captured, complete according to the reader. Both current notices are included regardless of subject.
- Planning pages visited: 1 POM transparency page; 10 linked official document previews enumerated. The previews were retained as attachments rather than treated as separate current notices.
- No access denial or failed page was observed. The live capture had no caps or loops. The reader's configured maximum remains 60 pagination clicks for future board growth.
- `licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false`. The public POM page does not constitute a reliable granted-license register or a schedule feed.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villanueva_de_la_jara` passed (2 tests), covering a non-urbanism employment notice, two-page board pagination, and official planning document parsing.
