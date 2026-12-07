# Flix — INE 43060

## Official notice sources

- [Gestiona board](https://flix.eadministracio.cat/board/) — live HTTP 200. It identifies itself as Flix's electronic notice board and returned the official empty-table marker (“No s'han trobat elements”), with no rows or pagination control. The shared `municipio.gestiona_board.read_board` reader confirms a complete empty current list.
- [Flix municipal e-TAULER index](https://tauler.seu-e.cat/inici?idEns=4306070005) — linked from the municipality's [web map](https://www.flix.cat/mapa-web/) as “E-TAULER – Tauler d’anuncis”. Its public API separates archived notices (`/api/edictes`) from current notices (`/api/rss`). The adapter reads both and follows each public notice detail for classification and document IDs.
- [Flix “Tauler d’Anuncis” page](https://www.flix.cat/ajuntament/informacio/tauler-danuncis/) — the official website page says it lists notices in exposure and links to e-TAULER. Its page returned HTTP 500 in live requests, so it is recorded as a source gap; e-TAULER is the official alternative linked from that page.
- Other linked municipal list pages were read without topic or date filters: [Exposició pública](https://www.flix.cat/ajuntament/informacio/exposicio-publica/), [Exposició pública de projectes](https://www.flix.cat/ajuntament/informacio/exposicio-publica-de-projectes/), [Consultes públiques prèvies](https://www.flix.cat/ajuntament/informacio/consultes-publiques-previes/), [Convocatòries de selecció de personal](https://www.flix.cat/ajuntament/informacio/convocatories-de-seleccio-de-personal/), and [Ajuts i subvencions](https://www.flix.cat/ajuntament/informacio/ajuts-i-subvencions/). These lists supplement the e-TAULER union. Item dates are left empty where the list page does not state them.
- The official [eBandos page](https://www.flix.cat/ajuntament/informacio/ebandos/) has no exposed notice list in its public HTML. It describes a separate community information channel; it is not presented as an official notice-board archive.

The general [Butlletí Oficial de la Província de Tarragona](https://www.dipta.cat/bopt/) and independent procurement profile are not municipal dedicated archives and are not ingested. The Diputació's general notice board is also outside this municipality capture.

## Live capture and coverage

The live capture was run on 2026-12-05 with the requested virtualenv via `municipio.anuncios_runner.update`; `manifest._output_dir` pointed to the workspace `evidence/` directory. The captured files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; source snapshots include the Gestiona HTML, paged e-TAULER API JSON/RSS, and public municipal pages.

The capture returned `status: ok`, **591 rows**, `clicks: 56`, and `truncated: true` (`complete: false`). It visited one Gestiona board page (0 notices), 52 e-TAULER archive list pages, one e-TAULER RSS page, 514 e-TAULER notice-detail pages, and six municipal WordPress list pages (five HTTP 200, one HTTP 500). e-TAULER contributed **514** notices: 507 historical API records and 7 current notices from RSS, with publication and withdrawal dates, classifications, stable notice IDs and document/diligence links. Its publication dates range from **2017-01-19 through 2026-11-26**. Five accessible municipal website lists contributed 77 additional rows: 62 personnel, 7 subsidy, 4 consultation, 2 public-exposure and 2 public-project entries; 5 directly link to PDF files. The full notice union is not filtered by category. Raw page evidence is under `evidence/source_pages/`; the paginated e-TAULER list response snapshot is `evidence/etaluer_pages.json`.

The e-TAULER archive API reports **517** total records, but its live paginated list exposed 507 unique historical IDs: pages 1–50 returned 10 rows each, page 51 returned 7, and page 52 returned 0. The RSS feed returned 7 active records, leaving a 3-record mismatch against the API's declared total. The capture preserves all 514 retrieved e-TAULER records and keeps `truncated: true` rather than claiming completeness. The inaccessible municipal “Tauler d’Anuncis” page is a second documented gap. Recheck the archive and municipal page after their public endpoints are corrected.

Available metadata is preserved without inferred dates: official title, description, publication and withdrawal dates when supplied, classification/category, e-TAULER record ID, municipal source/detail URL and attachment links. All 514 e-TAULER rows have publication dates; the 77 municipal category-list entries had no item-level date in those lists, so their date fields remain empty. The capture contains 1,026 attachment links. Source list URLs remain attached to each row.

## Projects and other normal outputs

The municipality's [“Exposició pública de projectes” page](https://www.flix.cat/ajuntament/informacio/exposicio-publica-de-projectes/) contains two historical document links, but it is a static page last updated in 2017 rather than a reliable current planning feed or register. No dependable current municipal project feed was verified, so `proyectos.enabled` is false with that limitation documented. Licenses and schedule are disabled; `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_flix` — 5 tests passed. Tests cover a non-urbanism employment notice, stable ID/date/attachment parsing, list pagination, truncation on a short archive, multiple official website list entries, and same-title notices with distinct dates.
- Live runner capture returned 591 real notices. It is intentionally marked partial because of the API total mismatch and the HTTP 500 municipal notice-page mirror.
