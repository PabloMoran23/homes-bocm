# Bellpuig: public notices and planning sources

## Notice sources reviewed

- The [Ajuntament de Bellpuig electronic notice board](https://www.bellpuig.cat/tramits/tauler-electronic) links to the AOC e-TAULER for entity `2505010007`: <https://tauler.seu-e.cat/inici?idEns=2505010007>.
- The municipal site separately lists the [EMD de Seana e-TAULER](https://www.bellpuig.cat/emd-de-seana/etauler-de-la-emd-de-seana), entity `7006960009`: <https://tauler.seu-e.cat/inici?idEns=7006960009>. This is a dedicated official board for an entity within Bellpuig and is included in the union.
- Both boards expose public listing, detail and evidence endpoints under `https://tauler.seu-e.cat/api/`. The public entity metadata says `amagarHistoric: false`. The capture reads every page from the unfiltered listing, including historic notices, then reads each notice's detail and signed evidence XML. It does not filter by subject, date, category or status.
- The [older Gestiona electronic seat](https://bellpuig.eadministracio.cat/) still responds, but its `/board/` route currently displays “La pàgina sol·licitada es troba deshabilitada en aquests moments.” The current municipal Portal Electrònic points to the AOC board above; no active notice list was discoverable on the old seat. We therefore capture the current linked boards and document this retired route as a gap rather than treating it as a third available board.

## Live capture

Executed `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-07. The capture wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

| Official board | Listing pages visited | Notices captured |
| --- | ---: | ---: |
| Ajuntament de Bellpuig (`2505010007`) | 25 | 615 |
| EMD de Seana (`7006960009`) | 1 | 7 |
| Deduplicated union | 26 | 622 |

The runner reported `truncated: false` and `complete: true`. The 622 rows include 613 historic and 9 active notices. Documented publication dates span `2018-10-30` through `2026-12-01`; 611 notices have an end date. All 622 have a description, expediente and source filename in evidence, and all 622 have at least one linked document endpoint. 605 have an original subject category; 17 have no subject category recorded. Original classifications (including category/provenance labels), public notice detail URLs, dates, attachments, expediente and filenames are retained. The API does not expose a distinct procedure field in the captured notice schema. Notice IDs use the AOC entity and notice IDs, so Bellpuig and Seana IDs are globally distinguishable and stable.

The public categories span Secretaria (383), Intervenció (169), Urbanisme (48), Recursos Econòmics (2), Contractació pública (2), Ordenances i reglaments (1), and 17 without a subject category. This is the source's distribution, not an adapter filter.

The general [Butlletí Oficial de la Província de Lleida](https://www.diputaciolleida.cat/butlleti-oficial-de-la-provincia/) and independent [Catalan public procurement profile](https://contractaciopublica.cat/ca/perfils-contractant/detall/BELLPUIG?categoria=0) are useful related sources but are outside the requested notice-board capture. BOP references already appearing inside notice descriptions or filenames remain preserved as source metadata. The separate procurement feed is not the municipal board.

## Planning output

The official [municipal POUM page](https://www.bellpuig.cat/tramits/informacio-urbanistica/pla-d2019ordenacio-urbanistica-municipal-poum) says the POUM is Bellpuig's municipal planning instrument and publishes a current document inventory. It links the consolidated urban-planning rules and modifications 1–12; the adapter emits 13 document records from this page, without adding unverified dates or geometry. The page also links to the [Catalan Urban Planning Register (RPUC)](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?sortColumn=data&reqCode=cerca&sortDirection=1&pagingPage=2&municipiSel=25050&) and the Diputació de Lleida's [Bellpuig planning viewer](https://oden.diputaciolleida.cat/sitmun/inicio.jsp?app=10&lang=ca&ine=25050&user=publicpoum&password=public). These support enabled municipal planning output. No geometry is asserted by the adapter.

The old municipal Gestiona notice route is disabled, but the currently linked AOC boards produced notices successfully, so this is not an empty or blocked capture. Licences and schedule remain disabled because no public reliable feed was verified.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bellpuig` passes. The tests verify a non-urbanism budget notice, preservation of its original category, and traversal of multiple listing pages.
