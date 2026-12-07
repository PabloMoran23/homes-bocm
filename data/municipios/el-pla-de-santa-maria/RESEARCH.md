# El Pla de Santa Maria — INE 43108

## Official sources and scope

- [Seu electrònica](https://seu-e.cat/ca/web/pladesantamaria) links its **Tauler d'edictes** to the AOC e-TAULER for ens `4310800000`.
- [Municipal board](https://tauler.seu-e.cat/inici?idEns=4310800000) is the capture source. Its public API exposes active and historical notices. The reader sends the unfiltered `state: 0` request and follows the API-reported page count. It does not filter by subject, category, or date.
- [Official board API](https://tauler.seu-e.cat/api/edictes?page=0&size=25&sort=dataPublicacioEfectiva%2Cdesc&ens=4310800000&locale=ca) provides the paginated list. Each captured row also links to the AOC detail page, document-info endpoint(s), and signed evidence endpoint where available.
- The [Convocatòries de personal transparency page](https://seu-e.cat/ca/web/pladesantamaria/govern-obert-i-transparencia/informacio-institucional-i-organitzativa/empleats-publics/convocatories-de-personal) was inspected. It is an informational page with a generic client-loaded dataset widget, not a second e-TAULER or exposed notice archive. Employment notices that are on the official board are included without filtering.
- The [general BOP link](https://www.dipta.cat/ebop/) and [contracting profile](https://seu-e.cat/ca/web/pladesantamaria/govern-obert-i-transparencia/contractes-convenis-i-subvencions/relacio-de-contractes/licitacions-en-tramit-perfil-de-contractant) are useful separate services. The BOP is a general provincial gazette and the profile is a separate procurement service; neither is represented as a missing municipal-board feed.
- The municipality’s [planning page](https://seu-e.cat/ca/web/pladesantamaria/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) links to the Generalitat’s [RPUC](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=43108&reqCode=cerca) and [MUC](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43108&set-locale=ca) for planning instruments and zoning. These are not a reliable feed of discrete municipal projects/approvals for the standard project output, so `proyectos.enabled` is false. Urbanism notices published on the board remain in the notice capture.

## Capture

Live `municipio.anuncios_runner.update` run on 2026-12-06 using the requested local Python environment and `manifest._output_dir = evidence/`:

- Result: `status=ok`, 253 rows, 11 list pages visited (page indexes 0–10), 253 pending classification; `truncated=true` / `complete=false`.
- For all 253 listed notices the publication and withdrawal dates were available and normalized as ISO dates. Publication dates range from `2018-11-06` to `2026-11-18`. There are 161 distinct original classification strings. Original AOC classifications, descriptions, source state, source URLs, and available procedure/file metadata are preserved. The AOC API has no separate procedure field, so `procedimiento` is left empty rather than inferred from the category.
- 252 notice detail pages and all 253 signed evidence responses were available, yielding 253 expediente names and filenames and 252 document link sets. The remaining notice, ID `178635` (`EDICTE`, publication date `2018-11-06`), remains in the output with its list and evidence metadata. Its detail endpoint returns HTTP 403 `edicte-retirat` (“the notice is not visible”); its public signed evidence endpoint still works. This single detail-page restriction is why the state is partial.
- Category coverage includes non-urbanism notices such as employment selection, elections, grants, tax rolls, environment, and other administrative matters. No category or date filters are used.
- Captured files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The state records 253 rows, 11 pages, and `complete: false`.

The list page count and total count are checked. A page failure, inaccessible notice detail/evidence page, malformed page, or inconsistent total is surfaced through `truncated=true`; summary metadata is retained when a detail page fails. IDs are stable and globally namespaced as `aoc-etau-4310800000-<id_edicte>`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_pla_de_santa_maria`: 4 tests passed.
- Tests cover a non-urbanism employment notice, two-page pagination, stable metadata/date parsing, a retired detail page with public evidence fallback, and refusal to misreport an unrecognized response as an empty board.
