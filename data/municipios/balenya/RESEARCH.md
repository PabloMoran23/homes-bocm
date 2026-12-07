# Balenyà source research

## Official notices

- The municipal [Anuncis i Edictes page](https://www.balenya.cat/ajuntament/anuncis-i-edictes) identifies e-Tauler as the certified electronic notice board and links to it through `https://www.balenya.cat/url_etauler`.
- That official redirect resolves to the AOC e-Tauler for Balenyà: [https://tauler.seu-e.cat/inici?idEns=801740003](https://tauler.seu-e.cat/inici?idEns=801740003). The source also exposes the public listing API at `https://tauler.seu-e.cat/api/edictes` and detail pages at `https://tauler.seu-e.cat/detall?idEns=801740003&idEdicte={id}`. The adapter requests every page, retains active and historic entries, and visits each notice detail for its published documents and diligences. It does not filter by category, topic, or date.
- The municipal [transparency entry for the edict and notice board](https://seu-e.cat/ca/web/balenya/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) was also discovered. Its page returned HTTP 403 to the direct read-only client, so it was not scraped separately. The municipality's official e-Tauler redirect is accessible and exposes its full active and historic list. This direct-page access issue did not truncate the captured e-Tauler source.
- The municipal homepage has a short current-notice summary at [balenya.cat](https://www.balenya.cat/), but e-Tauler provides the full source list and history. The RSS links there are other editorial feeds, not substitutes for the certified notice board.
- The general [BOPB](https://bop.diba.cat/) and the separate contracting profile are useful municipal links but are not dedicated notice-board mirrors; they are outside this notice capture.

### Notice capture evidence

Live run: `municipio.anuncios_runner.update`, with `manifest._output_dir` set to `evidence/`, on 2026-12-07. The preserved output is [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl) and [evidence/anuncios_state.json](../../../evidence/anuncios_state.json).

- Board list pages visited: 5 (page indexes 0 through 4, page size 100); reported total and captured unique notices: 437.
- Active notices: 3. Historic archive notices: 434. No category, subject, or date filters were sent.
- Every notice has a publication date (range `2021-11-15` to `2026-11-20`), title, description, expediente/document ID, source detail URL, source classification data, and an attachment link. Withdrawal date is present for 436/437 notices. The source `Procedència` field was exposed for 426/437. Attachments preserve official e-Tauler document/diligence API URLs; source category/classification objects are retained verbatim.
- Result state: `complete: true`, `rows: 437`, `clicks: 4` (four additional pages after the first), `truncated: false`.
- An employment notice is included: “Acta del tribunal qualificador del resultat de la prova psicotècnica i valoració de les competències professionals del procés selectiu d'una plaça de tècnic/a d'administració general de l'Ajuntament de Balenyà” (published `2026-11-18`). Other subjects in the same list include planning and municipal ordinances.

## Planning output

- The municipal transparency [Planejament urbanístic entry](https://seu-e.cat/ca/web/balenya/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) directly links to the Generalitat's [RPUC](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html) and [MUC](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08017&set-locale=ca). The RPUC public [municipal query](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=08017&idioma=ca&firstRecord=0&rpp=100&sortDirection=desc) supports filtering by municipal INE code and returns instrument metadata; its detail endpoint exposes dates and document IDs with public PDF links. This is a verified planning feed, so `proyectos.enabled` is true. It is separate from announcement capture.
- A live RPUC query returned 37 index entries, of which 31 identify `municipi: Balenyà`; all 31 municipality-matched records and their RPUC detail metadata were captured to [evidence/proyectos.jsonl](../../../evidence/proyectos.jsonl). Publication dates range `1997-06-25` to `2025-11-21`; approval dates range `1997-04-30` to `2025-10-15`. The records cover the NNSS, amendments, partial plans, a special plan, and urban improvement plans. The RPUC response does not provide project geometry, so coordinates remain empty and `publication_ready` is false.
- No reliable public register of granted licences was verified; `licencias.enabled` remains false. `schedule.enabled` is false and missing-coordinate jitter is disabled.
