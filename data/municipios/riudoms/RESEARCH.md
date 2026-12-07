# Riudoms source research

## Municipal notices

The Ajuntament's official [eTràmits page](https://www.riudoms.cat/tramits) lists “Anuncis i edictes (e-TAULER)” and links to the AOC e-TAULER for municipal entity code `4312990004`: <https://tauler.seu-e.cat/inici?idEns=4312990004>. The municipality's [Seu-e tablon page](https://seu-e.cat/ca/web/riudoms/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) is another official navigation/mirror page for the same municipal notices. The board explicitly exposes active and historic notices.

The public AOC interface uses `GET https://tauler.seu-e.cat/api/edictes?ens=4312990004&locale=ca&page=N`; the API reports total pages and records. The adapter followed every page without category, subject, state, or date filters, then read each notice's public detail, document-info, and evidence endpoints. Notice detail pages have stable URLs at `https://tauler.seu-e.cat/detall?idEns=4312990004&idEdicte=<id>`. AOC evidence metadata was retained where exposed; attached document downloads are returned by AOC as signed public links.

The local capture on 2026-12-07 visited 60 listing pages and returned 598 unique notices: 12 active and 586 historic. State is complete (`truncated: false`). Every notice has a publication date (range `2017-09-06`–`2026-12-04`); 597 expose an end date. The source exposed a subject category on 557 notices and procedure/subcategory on 226. It exposed an attachment link on all 598 and expediente plus original filename in evidence on 65. Missing metadata fields are left empty; no dates or coordinates were inferred. Categories include Recursos Humans, Recursos Econòmics, Urbanisme, Ordenances i reglaments, Medi Ambient, Contractació pública, and others. All new notice records remain pending classification.

Capture evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning feed

The municipal site maintains dedicated [general urban-planning](https://www.riudoms.cat/planejament-urbanistic-general) and [derived urban-planning](https://www.riudoms.cat/planejament-urbanistic-derivat) inventory pages. Both were fetched and parsed separately from e-TAULER. The verified inventory currently has three general-plan modifications (nos. 36, 38, and 40) and one derived special plan for a vehicle dismantling facility. Linked source documents are retained. The page documents DOGC publication on `2026-10-20` for modification 36; the other records have no explicit publication date on those pages. The inventory does not provide project geometry, so coordinates are null and records are not marked publication-ready. The live output was four records at `evidence/proyectos.jsonl`.

Other useful official urban-planning pages include [local works projects](https://www.riudoms.cat/projectes-dobra-local) and the [municipal planning transparency section](https://seu-e.cat/es/web/riudoms/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme). These are not added as duplicate planning notices: the dedicated planning inventories above provide the verified planning feed, while all notice-board subjects, including planning, are already captured in e-TAULER.

## Scope notes and validation

The municipality also links a separate contractor profile for procurement and general BOPT (Butlletí Oficial de la Província de Tarragona) publications. Neither is a dedicated municipal notice board/archive, so they are not included in this capture; the e-TAULER itself contains notices in the `Contractació pública` category. The eTràmits page also lists other municipal services, but those are not publication lists.

The local runtime could not validate the AOC and municipal web certificate chains, so the public HTTPS GET reader is configured with certificate verification disabled for these sources. No credentials or write requests are used. Deterministic parser and pagination tests pass with:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_riudoms
Ran 3 tests ... OK
```
