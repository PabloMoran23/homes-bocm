# Santiurde de Toranzo: notice-board coverage

## Official sources checked

- Municipal website notice archive: <https://www.ayto-santiurde.com/ayuntamiento/actualidad-municipal/tablon-de-anuncios/>. The archive exposes five linked listing pages. The adapter followed pages 1–5, each with 12 notice cards, then fetched all 60 linked notice pages. Page 5 has no next-page link. No keyword, subject, category, or date filtering is applied.
- Electronic sede: <https://sedesantiurdedetoranzo.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/eMiservicio/41E6BF9D755E4825AF8E6B49E85B5079.asp>. Its “Tablón de anuncios” link resolves to the public SimplificaCloud board at <https://sedesantiurdedetoranzo.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/Externos/ASP/enlacesPortada/EnlacesPortadaSede.asp?enlacePortada=tablon>. The board showed one active notice and its detail page, with a PDF and XML attachment. No page controls were rendered. The visible “Búsqueda avanzada” postback returned the same listing, so no separate public archive was exposed there.
- The general Boletín Oficial de Cantabria is not ingested as an independent feed. Individual municipal archive entries link to BOC notices where available, and those direct source links are retained with the record. The separate contracting profile is also outside the municipal board capture.

## Live capture

Captured 2026-12-06 through `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`. Result: 61 unique notices, `clicks: 4`, `truncated: false`, `complete: true`; all 61 are stored with `clase: pendiente`.

- Municipal archive: 60 notices on five listing pages; 60 detail pages visited. Publication dates are present for all 60, from 2020-09-23 through 2026-10-14. All 60 have descriptions; 8 have an explicitly extracted expediente; 0 expose a separate procedure label; 47 have one or more attached links.
- Electronic sede: 1 current notice, dated 2026-11-12, with explicit validity end date 2026-12-13. Source fields preserved: procedencia “NOTARÍA DE VILLACARRIEDO”, document type “Edicto”, origin “Procedencia externa anuncio”, and acta number 475/2026. Its detail page exposes PDF and XML download links.
- Union: no duplicate title/date pair was found between the two feeds. Overall date range is 2020-09-23 to 2026-11-12. Descriptions are present on all 61 records, 9 records have an expediente/document number, 1 has a fecha_fin, 48 records have attachments (50 links total), and all classes remain pending.

Source evidence is preserved in `evidence/source_pages/`: five archive listing pages, 60 municipal notice pages, the sede homepage, board and notice detail, and the static PGOU page checked below. The capture output is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning and other feeds

The municipal homepage links to a static page titled “Presupuestos Iniciales y Orientaciones básicas del P.G.O.U.” at <https://www.ayto-santiurde.com/ayuntamiento/normativa-municipal/presupuestos-iniciales-y-orientaciones-basicas-del-p-g-o-u-de-santiurde-de-toranzo/>. It contains an advance-plan document and planning maps, not a current inventory of planning cases or a reliable planning feed. Therefore `proyectos.enabled` is false pending a verifiable feed. `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santiurde_de_toranzo` passes four deterministic tests. Coverage includes a non-urbanism notice, following multiple listing pages, attachment and explicit metadata parsing, and the electronic-sede notice fields.
