# Valldemossa municipal publication sources

Research and live capture: 2026-12-06.

## Announcement capture

- Primary official source: [Valldemossa electronic notice board](https://valldemossa.sedelectronica.es/board/), hosted by the municipality's Gestiona e-office. The board is configured at this exact URL and read by the shared `municipio.gestiona_board` reader.
- The live `anuncios_runner.update` capture returned `status=ok`, 2 rows, 0 pagination clicks, and `truncated=false`. The fetched first page contained both records and no “Mostrar más”/pagination control, so the reader reached the end of the currently exposed list.
- Both records are versions of the same public-employment procedure, retained separately because they have distinct official document IDs and Catalan/Spanish titles:
  - `https://valldemossa.sedelectronica.es/preview-document/96d33887-5719-467a-b770-e41a5084d37c` — “Coneixement general del municipi de Valldemossa (CATALA)”.
  - `https://valldemossa.sedelectronica.es/preview-document/dee06372-4de1-4580-9edf-fe34b018075a` — “Conocimiento general del municipio de Valldemossa (CASTELLANO)”.
- Source metadata for both: publication date `2026-06-22`; file/expediente `583/2026`; procedure `Seleccions de Personal i Provisions de Llocs de treball`; original category `Anuncios`; description repeats the document title. No end date is exposed in the board rows. The runner preserved the official preview URL, which opens the electronic document and exposes its PDF preview.
- The shared capture marks the records `clase=pendiente` for subsequent classification. No subject filter is used.
- Evidence from this capture is in `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and the saved public responses `evidence/board_page_1.html` and `evidence/preview_*.html`.

## Other official lists and archives checked

- The [municipal website](https://ajvalldemossa.net/es) links to the electronic office and also exposes [Archivos y Documentos](https://ajvalldemossa.net/es/archivos-y-documentos?page=1). This is a general municipal document library, not a second notice-board list: it includes administrative documents and at least one archived 2018 BOIB publication, but does not present a comprehensive archive of all board notices. It is recorded as a useful historic-document link; its unrelated library contents are not folded into the current board capture.
- The official [Catàleg d'Elements i Espais Protegits](https://ajvalldemossa.net/es/taxonomy/term/76) exposes static planning materials (including protection rules, plans and a BOIB publication). The [archive's page 9](https://ajvalldemossa.net/es/archivos-y-documentos?page=9) also lists older municipal planning documents. These are reference-plan documents, not a current inventory/feed of active planning projects. No reliable municipal active-project feed was verified, so `proyectos.enabled=false`; this does not disable announcement capture.
- The [BOIB official gazette](https://www.caib.es/eboibfront/) publishes Valldemossa notices, but is the general Balearic gazette, not a dedicated Valldemossa issue archive or municipal mirror. It is therefore outside this municipal-board capture. An example in the municipal document library is its archived copy of the [2018 Catàleg publication](https://ajvalldemossa.net/sites/cilma_valldemossa/files/2019-06/BOIB%20n%C3%BAm.%2065%2026.05.2018%20Edicte%20aprovaci%C3%B3%20de%20les%20esmenes.pdf). BOIB and general procurement feeds are not represented as a municipal-board coverage gap.
- The Consell de Mallorca electronic-board material reviewed describes the Consell's own board and bodies, not an exposed Valldemossa municipal mirror. No additional Valldemossa board hosted by the Consell was verified.

## Coverage and validation

- Current municipal board capture: complete for the list exposed on `2026-12-06`, 2 notices, 1 page, no failed pages or page cap.
- Historical coverage: the live Gestiona board is the present exposed list, not a full historical board archive. The municipal document library is not a comprehensive notice archive. This is the limit of public sources verified for municipal board notices.
- Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valldemossa` passed 2 tests, including a non-urbanism notice and multi-page traversal/deduplication.
- Licences and schedule remain disabled. Missing coordinates are not jittered.
