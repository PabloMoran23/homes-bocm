# Sariego — INE 33065

Verified live on 2026-12-06. Municipal notice capture currently contains 13 notices from the official electronic seat. Captures retain the source publication date and exposure end date when present; no titles or subject categories are filtered. New rows remain pending classification.

## Official sources

- https://sariego.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx — official public “Anuncios publicados” list, HTTP 200. One listing page visited; 13 notices, dated 2026-10-05 through 2026-12-03. The list includes both “Ayuntamiento de Sariego” and “Otras administraciones” areas. All 13 list entries were captured with official document links and publication dates; exposure-end dates also appear in list markup.
- https://sariego.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx — official RSS exposed by the list, HTTP 200, 13 entries. Its items match the current listing set; it adds no additional records. Useful subscription link.
- https://sariego.sede.e-ayuntamiento.es/action/infopublica?method=enter — official link labelled “Acceso al Tablón de Anuncios anterior al 12/01/2026”, HTTP 200. This is a separate OpenSIAC archive, not the current board. The accessible page exposes 31 `infopublica_ver.action` detail links across municipal and other-administration groups, but uses an incompatible table structure and the current adapter does not extract those rows or traverse its pagination. `anuncios_state.complete` is therefore false (`truncated: true`); historic coverage is incomplete and is a known gap.
- https://www.sariego.org/urbanismo1 — municipal urbanism page identifies the current Plan General and links to the register.
- https://www54.asturias.es/rpgur/action/publico/gestionConsulta?idInstrumento=1893&method=retrieve — official Principality RPGUR detail for “Plan General de Ordenación de Sariego - vigente”, expediente C-0620/06. Record metadata includes approval 2007-03-01 and BOPA publication of the consolidated text 2008-12-30. It provides the current planning instrument; no project geometry was verified. The BOPA is cited only as the plan’s publication document, not scraped as a general provincial feed.

The public old archive can be revisited through the official link above. The general BOPA, procurement services, and unrelated provincial feeds are outside this municipal capture.

## Capture and validation

The adapter requests the current seat list, follows discovered page links with a visited-URL guard, deduplicates by stable official document URL, then inspects the disclosed legacy archive. A page/read failure, pagination loop/cap, or unparsed archive marks the BoardResult truncated. Current live call via `municipio.anuncios_runner.update` wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: 13 current notices, 2 pages/sources visited, `complete: false` due to the archival parser gap. The real rows include employment, budget, planning and general public notices, without category filtering. Attachment links/categories/procedure descriptions are not present in the list rows and were not invented or fetched from individual notice pages.

The normal project output is enabled for the verified current plan. `licencias.enabled`, `schedule.enabled` and `geocode.jitter_missing` are false. Project coordinates remain null.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sariego` passes 2 deterministic tests, including a non-urban notice and pagination across multiple listing pages.
