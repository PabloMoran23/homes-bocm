# Riudellots de la Selva — official publication sources

Research and live capture: 2026-12-06. All access used public, read-only HTTP requests.

## Municipal notice board

- The municipality's official [electronic office](https://seu-e.cat/ca/web/riudellotsdelaselva) links its **Tauler d'edictes** to the dedicated AOC e-TAULER for municipal entity `1715010007`: [public board](https://tauler.seu-e.cat/inici?idEns=1715010007).
- The list is exposed through the public JSON API `https://tauler.seu-e.cat/api/edictes` and its matching public detail URLs `https://tauler.seu-e.cat/detall?idEns=1715010007&idEdicte={id}`. This is the municipality's own dedicated board mirror hosted by AOC, not the general BOP Girona or a separate procurement service.
- The public API returns current and historic entries together (`amagarHistoric: false`). The adapter walks every reported page (25 entries per page), with no topic, category, or date filtering. It preserves titles, descriptions, explicit publication and withdrawal dates, source document ID, original classification list, status tags, and official notice URL. The public listing includes no procedure field or file attachment URL; the original `Procedència` class remains in the source classification list, and records link to the official notice detail page where attachments are exposed.
- Useful separate links: [official planning catalogue](https://seu-e.cat/ca/web/riudellotsdelaselva/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic-200) and [municipal procurement profile entry point](https://seu-e.cat/ca/web/riudellotsdelaselva). They are not additional notice-board sources. The official planning page is a static reference library of regulations, modifications, and documents rather than a structured feed of active planning cases; therefore `proyectos.enabled` remains false. Planning notices published on the board are included in anuncios.

## Live capture

Executed `municipio.anuncios_runner.update` with the manifest output directory set to the provided `evidence/` folder. Captured records and runner state are preserved there as `anuncios.jsonl` and `anuncios_state.json`.

The official API reported **1,095 entries on 44 pages** (zero-based pages 0 through 43 at 25 entries per page, final page partial). The live result returned **1,095 unique notices**, visited **44 pages** (43 subsequent-page transitions), and reported **complete** with no page failure, repeated page, or cap hit. Publication dates are present on all 1,095 entries and range from **2018-11-08** to **2026-12-02**; withdrawal dates are present on 1,094 entries and range from **2018-12-11** to **2026-12-31**. Descriptions are present on all 1,095 entries; 1,057 expose a `Matèries` category, while 38 have no such class. No separate procedure or expediente field is exposed by the list. The live capture includes non-urbanism categories (for example population, human resources, finance, ordinances, environment, and subsidies) as well as planning; no category was excluded.

No unrelated general provincial gazette or separate procurement feed is included, and the municipal board is not considered incomplete for omitting those services. The board/API was publicly accessible during this capture.

## Validation

Deterministic tests cover a non-urbanism notice, original category/procedure retention, full two-page traversal, and incomplete status after a failed page. Command: `python -m unittest municipio.test_riudellots_de_la_selva` using the requested batch virtualenv.
