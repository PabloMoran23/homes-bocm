# Silleda source research

Research and live capture: 2026-12-07. Sources were read with public GET requests; no login or write action was used.

## Notice sources

- [Official electronic notice board](https://silleda.sedelectronica.gal/board/): the municipal homepage identifies the platform as Gestiona (`espublico gestiona`). The shared `municipio.gestiona_board.read_board` reader follows its Wicket “more” request. The live read visited the initial board and one additional page request and returned 11 notices. Their explicit publication dates span `2025-02-05` to `2026-12-01`; the capture has no documented end dates. The source supplies titles, expediente, category, procedure, descriptions, and preview-document URLs. The published category and procedure are preserved as supplied, even where their wording appears inconsistent with a notice title.
- [Municipal “Boletíns e Anuncios” archive](https://silleda.es/boletins-e-anuncios/): links 21 distinct municipal employment bulletin PDFs. The capture includes all 21 and uses only dates printed in the linked bulletin titles, from `2018-01-02` to `2019-03-11`. These documents are the municipality's own archive publications; the announcements inside them may cover other authorities and are not represented as Silleda vacancies. No pagination was present on this archive page.

The live `municipio.anuncios_runner.update` capture wrote 32 deduplicated records to `evidence/anuncios.jsonl`; `evidence/anuncios_state.json` reports `complete: true`, one Gestiona pagination click and no truncation. All 11 board records had explicit dates, expediente, category, procedure and title; none exposed a closing date. All 21 archive records had a document link and an explicit date in the municipal listing title. The parser retains the original PDF URL and listing-page URL. No other dedicated Silleda board mirror or municipal gazette archive was found. The municipal site's general [Perfil do Contratante](https://silleda.es/perfil-do-contratante/) links to a separate procurement service; it is not a municipal notice board and is outside this capture. General provincial gazettes are likewise outside scope.

## Planning and other coverage

- [Official PXOM page](https://silleda.es/pxom/) publishes the municipal plan documents. The verified feed is retained in the normal project output as one PXOM inventory item with 164 linked plan documents (`evidence/proyectos.jsonl`). The public page does not provide project-specific geographic geometry or a reliable publication date for the inventory item; neither is inferred, and `publication_ready` is false.
- The site also links a [specific PXOM modification page](https://silleda.es/modificacion-puntual-no1-do-pxom-do-concello-de-silleda/), [Urbanismo archive](https://silleda.es/category/concelleria-de-urbanismo-medio-ambiente-obras-e-servizos/urbanismo/), and [PXOM access page](https://silleda.es/pxom/). These are planning references, not separate notice-board feeds. The live notice capture remains governed by the board and the municipal bulletin archive above.
- No reliable complete public register of granted licences was verified. `licencias.enabled` remains false. No municipal project schedule was verified (`schedule.enabled: false`), and missing geocodes are not jittered.

## Evidence and validation

- Capture files: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and `evidence/proyectos.jsonl`.
- Parser tests: `python -m unittest municipio.test_silleda` (4 tests pass). Coverage includes a non-urbanism employment bulletin, multi-page Gestiona parsing, explicit dates, planning-document links, and rejecting an unverified empty archive response.
