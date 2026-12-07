# Gurb: coverage and source research

## Official sources

- Municipal notices page: https://www.gurb.cat/ajuntament/anuncis-edictes. It describes the official e-Tauler service and links to Gurb's dedicated board at https://tauler.seu-e.cat/inici?idEns=810000000.
- Board interface: https://tauler.seu-e.cat/inici?idEns=810000000. The public interface uses AOC's JSON API. The adapter reads `POST https://tauler.seu-e.cat/api/edictes` with the municipality identifier `810000000`, requesting both `state=1` (current) and `state=2` (historic), with page size 100. It follows the API-reported total through every page and does not apply subject, date, or category filters.
- Public notice detail pages use URLs of the form `https://tauler.seu-e.cat/detall?idEns=810000000&idEdicte={id}`. The public detail API supplies the edict and diligence document references; document links use `https://tauler.seu-e.cat/api/documents/{uuid}/info?ens=810000000`.
- The municipal transparency index exposes a “Tauler d'edictes i anuncis” section at https://seu-e.cat/ca/web/gurb/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis, but does not expose a second notice listing in its page content. Gurb's municipal notices page points to the e-Tauler above.
- The municipality's official planning inventory is https://www.gurb.cat/ajuntament/normativa/urbanisme/planejament-urbanistic-en-tramit. It contains named current planning proceedings and is used for the normal projects output. The current inventory listed three records.
- The municipal site also links to the current planning page at https://www.gurb.cat/ajuntament/normativa/urbanisme/planejament-urbanistic-vigent. It describes the adopted Normes Subsidiàries and links their source documents. It is a plan reference, not a feed of additional current projects.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-06. The capture wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Result: 636 notices, 8 listing pages visited, `truncated=false`, `complete=true`.
- State split reported by the public API: 11 `ACTIU`, 624 `HISTORIC`, and 1 `NO_VISIBLE`. This is the union of current and historic list states, deduplicated by the stable e-Tauler notice ID. The separate API `state=0` total was also 636.
- All 636 notices had an explicit publication date, from 2015-02-12 through 2026-12-02. 553 also had a published withdrawal/end date. Dates were normalized from the API's explicit dates; no dates were inferred from titles or descriptions.
- Original API classifications are retained as supplied (including `concepte`, category, subcategory, and type). The records cover employment, urban planning, population, budgets, regulations, subsidies, and other listed subjects without filtering. The API does not expose a separate procedure or expediente field; those values are left unset. Descriptions are preserved when supplied.
- Public document metadata resolved for 635 notices, yielding 1,259 edict/diligence document references. One notice had no document reference in its public detail response. A notice without an attachment still retains its public detail-page URL.
- The first notice page included a land-use public notice, and the archive includes non-urbanism notices such as Gurb's employment selection results. The complete board is not limited to planning records.

The API reported both list states and their totals, all eight pages returned successfully, and the saved state is complete. Detail/API metadata that is absent from an individual record is left blank; it does not omit the notice from the capture. No general BOP feed or independent procurement platform is included: neither is Gurb's dedicated municipal notice board. The linked municipal planning inventory is kept as `proyectos`; it contains no published project geometry, so coordinates remain null and publication readiness remains false. No public granted-licence register or execution schedule was verified; licences and schedule are disabled.

## Test evidence

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_gurb` passes. Tests cover a non-urbanism employment notice, stable source fields and original classifications, the planning inventory, and pagination across current and archived list pages.
