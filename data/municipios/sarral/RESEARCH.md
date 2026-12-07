# Sarral: municipal notice and planning sources

Capture research and verification date: **2026-12-06**.

## Municipal notices

Sarral's official [Seu-e e-TAULER entry](https://seu-e.cat/ca/web/sarral/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) links directly to the [AOC e-TAULER for Sarral](https://tauler.seu.cat/inici.do?idens=4314230008). The latter is a dedicated municipal board, hosted by AOC. The reader uses its public API (`https://tauler.seu-e.cat/api`) and follows the pagination metadata; the board reports `amagarHistoric: false`, exposing current and historic notices in a single archive. No topic, date, status, or category is used as an inclusion filter.

The live board reported **341 notices in 35 pages** (pages 0–34; 10 records per page except the last page, which had one). Capture returned **341 unique records** and visited all 35 pages (34 pagination steps). The archive contained 6 `ACTIU`, 334 `HISTORIC`, and 1 `NO_VISIBLE` list entries. The API supplied a publication date for all 341 records, from **2018-10-18** through **2026-11-18**; 338 included a withdrawal/end date. The record details yielded 340 successful detail responses, 674 attachment links across 340 notices, and 187 reference links. The original source classifications are retained as both a rendered `categoria` and `categorias_originales`; capture does not infer a procedure or expediente where the feed provides none.

One historic entry, ID `176003` (“Nombre d'electors nacionals residents en el municipi. Octubre 2018”), remains listed with source tag `NO_VISIBLE`; its detail API returns HTTP 403 with the explanation that the notice is not visible. The public listing still supplies its title, category, dates, and stable source ID. The official e-TAULER signed-evidence endpoint is available at `https://tauler.seu.cat/api/edictes/176003/evidencia?ens=4314230008`; its link and returned XML are preserved in that record. Because detail access failed, `anuncios_state.json` correctly records `complete: false` even though all pages and all 341 list rows were captured. The evidence files are [anuncios.jsonl](../../../evidence/anuncios.jsonl) and [anuncios_state.json](../../../evidence/anuncios_state.json).

The board's per-notice BOPT reference links are kept where present. The general [Butlletí Oficial de la Província de Tarragona](https://www.dipta.cat/bopt/) is a separate provincial gazette and is not merged into this capture; the independent procurement profile is likewise outside the municipal board. The Diputació's general notice board is not a dedicated Sarral board and was not treated as an additional source. Sarral's transparency entry is the official publication path to e-TAULER; no second municipal archive was found on the council site.

## Planning feed

The official Seu-e [Planejament urbanístic page](https://seu-e.cat/ca/web/sarral/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) explicitly links to the Generalitat's [Registre de planejament urbanístic de Catalunya (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/). The public RPUC municipal query (`https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=43142&idioma=ca&firstRecord=0&rpp=50&sortColumn=data&sortDirection=desc`) returned **25 inventory records**; 18 rows name Sarral and seven rows name other municipalities within the RPUC query result. The adapter retains the complete query result with its registry identifiers and source details link. RPUC is the source for planning records, not a substitute for the full announcement board.

The RPUC register supports retrieval of municipal, detail, and document records and is documented by the Generalitat in its [RPUC consultation instructions](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/instruccions_per_a_la_consulta_i_descarrega_de_documents/). Project records do not claim geometry and are marked `publication_ready: false`.

## Configuration and validation

- `anuncios.enabled: true`, `anuncios.lector: adapter`, and the official board URL are configured in the manifest.
- `licencias.enabled: false`; no complete public grant register was verified. `schedule.enabled: false` and `geocode.jitter_missing: false`.
- The live local capture was run with `municipio.anuncios_runner.update` and `manifest._output_dir` set to `evidence/`.
- Deterministic parser and pagination tests pass with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sarral` (4 tests).
