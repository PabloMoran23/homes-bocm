# Sant Llorenç d'Hortons — INE 08222

## Official notice sources

- Municipal [Anuncis / Edictes](https://www.ajhortons.cat/ajuntament/anuncis-edictes) identifies AOC e‑Tauler as the certified electronic notice service and links to the board.
- Public board: https://tauler.seu-e.cat/inici?idEns=822270005 (redirects from the linked `tauler.seu.cat` host).
- The board is an SPA. Its public JSON API exposes an unfiltered `state=0` listing, with `totalPages`, active and historical notices, original classifications, titles, descriptions, publication and removal dates. Listing records have stable source `id_edicte` identifiers. The adapter visits all result pages and each notice detail endpoint; it preserves detail-document API links and attached URLs.
- Active-only results are 9; historical results are 925; `state=0` reports 934 total notices at research time. The sum is 934 and does not indicate a missing class or time window. The adapter requests the all-state listing to capture the union exactly once.
- e‑Tauler history is the public archive exposed by the municipal link. No separate municipal gazette or e‑Tauler mirror was identified. The Generalitat BOPB is a general provincial gazette, and the municipal profile-of-contractor is a separate procurement service; neither is included in this municipal notice-board capture. Useful links: https://seuelectronica.diba.cat/ (municipal hosted services) and https://bop.diba.cat/ (general BOPB, outside scope).

## Planning and other feeds

- The municipal [normativa urbanística page](https://www.ajhortons.cat/ajuntament/normativa/normativa-urbanistica/) identifies the POUM and points to the RPUC.
- The municipal transparency [planejament page](https://seu-e.cat/ca/web/santllorencdhortons/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) explicitly links the Generalitat [RPUC](https://dtes.gencat.cat/rpucportal/#/consulta/llistatResultats) and [MUC](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08222&set-locale=ca). These are authoritative planning references, but the verified pages did not provide a municipal project-feed endpoint or project rows suitable for this adapter; therefore `proyectos.enabled=false`. Planning coverage remains available through those official registers.
- Licences and schedule are disabled; no public grant register or official schedule feed was verified. Missing geocodes are not jittered.

## Capture evidence and coverage

Live local capture completed on 2026-12-06 with `municipio.anuncios_runner.update` and the manifest output directory set to `evidence/`:

- 934 notices captured, 9 tagged `ACTIU` and 925 tagged `HISTORIC` by the source.
- 10 listing pages visited (page size 100; API reported 10 total pages and 934 total items), plus all 934 public notice detail endpoints. The separate public document-info links are retained on each row; document contents were not downloaded.
- Publication dates are present for all 934 notices, from 2017-01-09 through 2026-11-30. Removal dates are present for 928; 6 have no source removal date.
- The source supplies a subject category on 850 rows. Common source categories include Recursos Humans (355), Govern (134), Ordenances i reglaments (114), Recursos Econòmics (63), Urbanisme (42), and Ensenyament (31). The original classification arrays and active/historic tags are retained for all records. No separate procedure field is supplied by the source.
- 934 notices expose a document UUID and public document-info URL. All source IDs are namespaced into deterministic IDs. The resulting `evidence/anuncios.jsonl` has 934 rows; `evidence/anuncios_state.json` reports `complete: true`, 10 pages, and 934 rows.

Capture is intentionally not filtered by subject, source category, publication date, or active status. The API reported matching total and page counts; all detail requests succeeded, so no known partial coverage remains for this board. A future failed/interrupted listing page or notice detail is surfaced as `truncated=true`; no authentication or access-control bypass is used.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_llorenc_d_hortons` passed (2 tests), covering a non-urbanism employment notice and two-page pagination with an attachment link.
