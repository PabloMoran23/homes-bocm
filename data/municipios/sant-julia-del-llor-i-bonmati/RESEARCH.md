# Sant Julià del Llor i Bonmatí: source research

## Notice capture

The municipal homepage exposes **Tauler d'anuncis** at [https://stjuliabonmati.cat/](https://stjuliabonmati.cat/). Its link opens the AOC eTauler for this entity, `idEns=1790320002`: [public eTauler](https://tauler.seu.cat/inici.do?idens=1790320002). The municipality's [Seu-e Tauler d'edictes i anuncis page](https://seu-e.cat/ca/web/santjuliadellloribonmati/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) independently links to the same eTauler and describes it as the place for edicts, announcements and other procedures in process. These are entry points to one board, not separate feeds.

The public SPA exposes an unfiltered paginated API at `https://tauler.seu-e.cat/api/edictes` and per-notice details under `/api/edictes/{id}?ens=1790320002&locale=ca`. The API returns both current and historic entries; the reader follows every page through `totalEdictes`, then reads each notice's details and keeps the published classifications. It does not filter by subject, state, category or date. Stable IDs are derived from the eTauler entity ID and its stable `id_edicte`. Document and diligence UUIDs are retained with public document-info links.

### Live capture: 2026-12-06

- Entry page: `https://tauler.seu.cat/inici.do?idens=1790320002`
- Pages visited: 26 (API page indexes 0 through 25, 25 records per page)
- Total notices returned: 642; API total remained 642 and no page/detail failures or repeated IDs were observed.
- Runner state: `complete: true`, `rows: 642`, `clicks: 26`.
- Publication dates: present on 642/642 entries, from `2017-06-01` through `2026-11-19`.
- Withdrawal/end dates: present on 636/642 entries; the remaining six are left empty.
- Published subject classification: present on 574/642; source labels include `Recursos Econòmics`, `Població`, `Govern`, `Recursos Humans`, `Urbanisme`, `Medi Ambient` and others. No category filtering is applied.
- Published document-type/procedure classification: present on 532/642; the source most often reports `Anunci`. All original classification arrays and tags are retained.
- Notice detail documents: 1,285 document/diligence references across 642 notices. The reader retains their UUIDs and the public AOC document-info URLs. Nineteen notices also expose explicit `adjunts` records.
- Snapshot evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` in the capture workspace.

Coverage is complete for the municipal eTauler snapshot captured. The municipal homepage and transparency-board link resolve to this same source. The general [Butlletí Oficial de la Província de Girona](https://www.ddgi.cat/web/nivell/252/s-0/butlleti-oficial-bop) and the separate procurement profile are not additional municipal board feeds, so they are not treated as missing capture sources. They can be useful for other searches, but are outside this board capture.

## Planning and other feeds

The official [municipal planning page](https://seu-e.cat/ca/web/santjuliadellloribonmati/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) links to the Generalitat's RPUC query specifically for municipality code 17903: [RPUC municipal query](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&tema=&comarcaSel=34&municipiSel=17903&fromPage=load). The public query is the verified planning inventory and is exposed as the municipal planning reference in normal project output. It does not supply a verified geometry or dates on the municipal reference page; those fields are left empty. The RPUC search is a public interactive inventory, not a stable machine-readable archive endpoint, so the current adapter records the inventory reference rather than asserting individual RPUC project dates or geometry.

No public register of granted construction/activity licences or a municipal execution schedule was verified. Accordingly, `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false. No coordinate is inferred.
