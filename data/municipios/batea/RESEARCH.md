# Batea: official notice and planning sources

## Notice board

- The Batea e-Office recognizes AOC's e-Tauler as the municipality's official electronic notice board: <https://seu-e.cat/ca/web/batea/estructura-i-certificats-digitals>. The site links to the board at <http://tauler.seu.cat/inici.do?idens=4302280001>, which redirects to <https://tauler.seu-e.cat/inici?idEns=4302280001>.
- The e-Tauler public list API is <https://tauler.seu-e.cat/api/edictes>; the live query used `ens=4302280001`, `locale=ca`, `size=100`, and consecutive page numbers. Its pagination reported 239 notices across three pages. Historic items are included (`HISTORIC`); the RSS feed at <https://tauler.seu-e.cat/api/rss?ens=4302280001&locale=ca&page=1> reported 10 current items, all 10 IDs present in the full list. No category, subject, or date filtering was applied.
- The captured list had 239 unique notices, all with a publication date. 232 exposed a withdrawal/end date. The date range was 2016-02-22 through 2026-11-26; exposed end dates ranged 2018-12-06 through 2026-12-31. Original e-Tauler classifications and tags are retained. The list categories included Personal (64), Edictes externs (46), Urbanisme (26), Serveis Municipals (18), Contractació (12), Pressupostos (5), Patrimoni (3), and 65 entries without a `Matèries` category. Notices remain `pendiente` for the shared classification pipeline.
- The capture requested three list pages and 239 detail records. 236 detail records were returned. Three historic detail API requests returned HTTP 403: IDs `180252`, `178737`, and `176771`. Their list-level title, description, dates, tags, and classifications remain captured where supplied. The reader marks the result `truncated: true` / state `complete: false` for these failed detail pages. The official RSS is a legitimate public alternative for current entries only; it has no extra IDs and cannot fill details for these historic notices. The list record remains publicly readable. No separate municipal archive mirror was verified.
- Attachment links use the stable public AOC document-info endpoint exposed by each detail record; it resolves to the current document URL when opened. Cross-notice references are retained as public e-Tauler detail links.

## Planning output

- Batea's official transparency page identifies the Generalitat's RPUC and MUC as its planning sources: <https://seu-e.cat/ca/web/batea/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic>. The municipal planning information page also directs users to those sources: <https://batea.altanet.org/normativa>. The MUC map is <https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43022&set-locale=ca>.
- The RPUC public search endpoint used is <https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica>, queried with municipal code `43022`, Catalan, offset 0, and page size 100. It returned 38 results, including regional/adjacent-municipality instruments; the adapter emits the 26 records whose listed municipality is exactly Batea. 24 of those records provide a source date. Each output preserves RPUC's title, instrument type, vigency, expediente and source links. No coordinates or geometry are inferred. This is a distinct planning feed from the notice capture.
- The RPUC current-planning inventory does not represent proposed municipal projects or building permits. `licencias.enabled` remains false because no reliable public register of granted municipal licences was verified. `schedule.enabled` is false and `geocode.jitter_missing` is false.

## Related official links outside this capture

- The e-Office also recognizes Batea's Catalan public procurement profile at <https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&keyword=batea&idCap=18702659&ambit=>. It is a standalone procurement service, not a municipal notice board, so it is not included in this capture.
- The Tarragona provincial gazette is a separate general publication. Individual municipal notices can mention it, but the general BOP is not a dedicated Batea board or municipal issue archive and is not included.

## Local validation

- `python -m unittest municipio.test_batea`: 2 tests passed using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.
- `municipio.anuncios_runner.update` wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: 239 rows, three list pages, truncated due to the three HTTP 403 detail responses described above.
