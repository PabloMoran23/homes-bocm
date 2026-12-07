# Creixell: sources and capture

Research and live capture: 2026-12-07. The capture uses anonymous, read-only HTTP requests.

## Official announcement sources

- [Creixell electronic notice board](https://creixell.eadministracio.cat/board/) is the primary Gestiona board. The [Creixell transparency entry](https://seu-e.cat/ca/web/creixell/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) links directly to this board. It exposes the full public list with document, expediente, procedure, category, description and publication date columns. The host is `eadministracio.cat`, so the adapter explicitly calls the shared `municipio.gestiona_board.read_board` reader rather than relying on its `sedelectronica.es` auto-discovery.
- [Anuncis i Publicacions](https://www.creixell.cat/ajuntament/anuncis-i-publicacions) is a second official municipal publication archive. Its current listing exposes 13 `.item` records; no next-page control was present during capture. The parser retains every card, links the item page, and includes all document links published in that card. Categories and dates are not consistently provided on this page and are left empty when absent.
- The [municipal “Edictes” landing page](https://www.creixell.cat/seu-electronica) points to the electronic seat. The [municipal notice board listing in Seu-e](https://seu-e.cat/ca/web/creixell/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) is a dedicated transparency mirror that links back to the same board, not an independent feed.
- The municipal [Perfil de contractant](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/perfil/Crei) is a separate procurement service and is not included as an announcement source. The general [BOP de Tarragona](https://www.dipta.cat/bopt/) is also outside this municipal capture. Where the municipality provides specific official POUM publication documents, those municipal copies are retained in the planning record below.

## Live announcement capture

The requested `municipio.anuncios_runner.update` run wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. It returned `status=ok`, 27 rows, `truncated=false`, and `complete=true`.

- Gestiona: one board HTML request plus one Wicket “show more” AJAX request; 14 current notices were returned. The shared reader preserved the official preview URL, document UUID, title, expediente, procedure, category, description and publication date. All 14 had dates, categories, procedures, expedientes, descriptions and source document URLs. The dated range is 2026-09-12 through 2026-12-03.
- Municipal archive: one listing page, 13 records. No pagination was exposed, and each card's item URL and document attachments were retained. No explicit publication dates or categories were present in those cards.
- The output is the deduplicated union of both feeds (14 + 13 = 27). No filtering by topic or date is used. All 27 are `clase: pendiente` from the shared pipeline. The board and archive currently expose overlapping municipal publications as separate source records; IDs remain source-specific and stable.
- The live board was not empty or inaccessible. No partial-coverage condition was observed in the two sources. The archive parser follows a same-host `rel=next` link if the site exposes one in a later capture, and marks the result truncated on a loop, cap, failed page or off-host redirect.

## Planning output

The official [POUM advance page](https://www.creixell.cat/arees/urbanisme/anuncis-oficials-avanc-del-poum) and [public-information document page](https://www.creixell.cat/arees/urbanisme/informacio-publica-avanc-del-poum) expose the municipal POUM advance and its files. The [Catalan Urban Planning Register (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/) is the authoritative source for in-force planning instruments. The project adapter captures the verifiable municipal POUM advance page as one planning record, with four linked official publication PDFs, and does not infer a publication date or geometry. The live record is in `evidence/proyectos.jsonl`; it reports `publication_ready=false`. Projects remain enabled. Licences and schedule are disabled; missing-coordinate jitter is false.

## Tests and limitations

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_creixell` passes three deterministic tests. Coverage includes a non-urbanism notice, following multiple archive pages and deduplicating the source union, and parsing the official POUM record. The notice capture covers records currently exposed by the board and archive; this does not claim a historical archive beyond the pages those sites expose.
