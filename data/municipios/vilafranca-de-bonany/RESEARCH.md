# Vilafranca de Bonany: official sources

Research and live capture: 2026-12-07.

## Municipal notices

- **Official e-sede and notice board:** [https://vilafrancadebonany.sedelectronica.es/board/](https://vilafrancadebonany.sedelectronica.es/board/)
- **Official municipal website:** [https://ajvilafrancadebonany.net/](https://ajvilafrancadebonany.net/). Its SEU ELECTRÒNICA link points to the e-sede above.
- The board is a Gestiona board (`*.sedelectronica.es`); the shared `municipio.gestiona_board.read_board` reader is enabled in the manifest and follows its Wicket “Mostrar más” pagination when present. It captures all categories without filtering.
- Live capture visited the board URL. The HTTP response was 200, 28,985 bytes, with two notice rows and no pagination control. Capture returned `status=ok`, `rows=2`, `clicks=0`, `truncated=false`; state records `complete=true`.
- Captured notices (both remain pending classification):
  - “CONVOCATÒRIA DE SESSIÓ PLENÀRIA ORDINÀRIA 09-12-2026 TAULER D´ANUNCIS”, category “Òrgans de govern”, procedure “Convocatòria de/d' El ple”, file/expediente `PLN/2026/8`, explicitly published 2026-12-03. [Source document](https://vilafrancadebonany.sedelectronica.es/preview-document/5748f91f-8c5b-4155-ab84-cd3385b60ed6).
  - “Acta_3_valoracio_merits_signed”, category “Ocupació pública”, procedure “Seleccions de Personal i Provisions de Llocs de treball”, file/expediente `596/2026`, description “P.I. Administratiu/va: valoració provisional fase mèrits i resultat provisional concurs-oposició”, explicitly published 2026-12-01. This non-urbanism item confirms the capture is not subject-filtered. [Source document](https://vilafrancadebonany.sedelectronica.es/preview-document/d7a5af9c-8aa1-421e-b0e4-e3eced9024f7).
- The public board response exposed no archive, history, date filter, or next-page control. No separate municipal archive or dedicated official mirror was found on the municipal website. It shows current board publications; withdrawn/expired notices not exposed there could not be enumerated. The capture is complete for the board response served during this run, not a historic archive.
- General [Butlletí Oficial de les Illes Balears](https://www.caib.es/eboibfront/) publication and independent procurement services are not dedicated municipal board feeds and are outside this capture. No separate municipality-only BOIB issue archive was found.

## Planning and other output

- The Govern de les Illes Balears provides the [Mapa Urbanístic de les Illes Balears (MUIB)](https://www.caib.es/sites/muib/es/aplicaciones_de_consulta-69600/) and an [official MUIB portal](https://muib.caib.es/mapurbibfront/index2.jsp). The public municipal page [for Vilafranca de Bonany](https://muib.caib.es/mapurbibfront/normativa.jsp?identitat=55792) exposes urban planning parameters. The Government describes MUIB as an informative, updating archive/visor of planning documents, warns it may not reflect recent changes, and says it does not replace consultation of approved and published rules.
- MUIB is useful for consulting the planning archive, but research did not verify a reliable incremental municipal feed of planning applications, projects, or decisions suitable for `proyectos.jsonl`. Therefore `proyectos.enabled=false`; this is a planning-project feed coverage gap, not a notice-board omission. No project rows are emitted.
- No reliable public register of granted municipal licences was verified; `licencias.enabled=false`. `schedule.enabled=false` because no schedule source is configured. Missing-coordinate jitter remains disabled.

## Evidence and validation

- Preserved live response: `evidence/board_initial.html`.
- Runner output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Deterministic parser tests cover source metadata, a non-urbanism notice, and following a second Wicket page. Run with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vilafranca_de_bonany` (2 tests pass).
