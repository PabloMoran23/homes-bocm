# Boimorto municipal capture research

## Official sources

- [Tablón electrónico del Concello de Boimorto](https://sede.boimorto.es/sxc/es/informacion/tablon/index.html), also linked as the Galician-language [Taboleiro de anuncios](https://sede.boimorto.es/sxc/gl/informacion/). The board is part of the municipal electronic office operated on the Diputación Provincial de A Coruña platform. Its landing page says the unfiltered view shows the 100 most recent notices and directs visitors to the date search to locate older notices.
- [Municipal PGOM document inventory](https://concellodeboimorto.es/es/documentos/34) on the Concello website. It lists 19 linked PGOM documents/areas, including the urbanistic regulations, municipal maps, and parish areas. This is the verified planning feed captured to the normal projects output.
- [Municipal website](https://concellodeboimorto.es/) for context and further planning material. The [PGOM landing page](https://concellodeboimorto.es/es/pgom) is another route to its planning documents.

The public board itself is the dedicated municipal notice mirror hosted by the provincial platform, so its records are in scope. The general [Boletín Oficial da Provincia da Coruña](https://bop.dacoruna.gal/bopportal/) and the separate contractor profile are not used as municipal-board feeds. The sede links to both as separate services; neither is needed to represent this board.

## Capture method and result

The adapter submits unfiltered date searches for each calendar year from 2010 through 2026, follows any numbered result-page links exposed by a response, and fetches each result's official detail page. It does not filter by subject, category, or date. It deduplicates by official detail URL and creates a stable ID from that source path. Notice attachments are taken from the official detail page.

Live capture was run with `municipio.anuncios_runner.update` on 2026-12-06 UTC, with `manifest._output_dir` set to the workspace `evidence/` directory.

- Board URL: `https://sede.boimorto.es/sxc/es/informacion/tablon/index.html`
- Annual archive searches: 17 (2010–2026 inclusive); 2010–2013 each returned a confirmed empty-results response.
- Result and detail pages visited: 388 total, recorded by the runner as 387 clicks beyond the initial request.
- Captured notices: 371, with 371 unique stable IDs. Runner state reports `complete: true` and `truncated: false`.
- Publication dates: 371 present, from 2014-02-27 through 2026-11-25, normalized to ISO `YYYY-MM-DD`.
- Original category labels: 371 present, including employment, environment, contracting, ordinances, social services, and other source headings. No category filtering is applied.
- Detail metadata: 369 descriptions, 294 expediente references, and 366 notices with at least one attachment. The source does not expose a distinct procedure field for these records.
- All captured detail and attachment links use absolute HTTPS URLs. Some older notices are legacy informational entries without an expediente or downloadable attachment.

The electronic-office board began returning records in 2014; the official year searches for 2010–2013 were confirmed empty. The main page's recent-100 notice cap is bypassed with the source-provided date search. No other dedicated municipal board or municipal gazette archive was found. Procurement feeds and the general provincial gazette remain outside this capture's scope.

## Planning, licensing, and schedule coverage

The municipal PGOM inventory is a reliable, public planning feed. The capture writes its 19 linked records to `evidence/proyectos.jsonl`; it is a document inventory, not an execution register, and does not provide verified geometries or project schedules. Licences and schedule are disabled. Missing-coordinate jitter is disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_boimorto` passes all four deterministic tests. Coverage includes a non-urbanism contracting notice, source dates/categories, detail metadata and attachments, a multi-page archive result, and the municipal PGOM inventory parser.
