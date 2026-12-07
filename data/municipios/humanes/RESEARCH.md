# Humanes (Guadalajara)

## Official notice coverage

- Primary source: [Municipal electronic notice board](https://humanes.sedelectronica.es/board/), hosted by the municipality's official Gestiona electronic office (`https://humanes.sedelectronica.es`). The manifest enables announcements and points the shared Gestiona reader directly to this board.
- The board exposes a search field and a **Mostrar más** control. Its public listing uses Wicket pagination; the shared reader followed the successive AJAX requests and deduplicated document UUIDs. The live read returned 49 notices across the initial page and four further loads, with `truncated=false`.
- No separate municipal notice board mirror or public board archive was exposed from the board page or electronic office. The electronic office also displays a homepage selection of recent notices; it is a rendered subset of the same official board, not a distinct feed. A public archive was not offered by the board.
- The Diputación's [Boletín Oficial de la Provincia de Guadalajara](https://boletin.dguadalajara.es/boletin/) is a general provincial gazette. It publishes some notices from Humanes but is not a dedicated municipal board or municipal issue archive, so it is not included in this capture. The municipal board is not considered incomplete for omitting it. Independent procurement services are likewise outside scope.

## Live capture

Capture date: `2026-12-06`.

The requested live `municipio.anuncios_runner.update` run wrote `anuncios.jsonl` and `anuncios_state.json` into the supplied evidence directory. It captured 49 notices from five board states (initial response plus four **Mostrar más** requests); all returned rows had source preview URLs and titles. Every captured notice had an explicit publication date. Publication dates ranged from `2016-02-15` through `2026-12-04`. All 49 rows included category, procedure, description, and expediente as well as title, preview URL, and publication date. The listing exposed no explicit end-date values. Original category and procedure text are retained without filtering; records are marked pending classification by the shared pipeline. The preview URLs are preserved as the official document links; the preview pages offer a generated “Descargar una copia” action rather than a stable attachment URL in the board listing.

Partial coverage: no active-page or pagination failures were observed. The board only exposed notices currently listed and did not expose an archive, so historical/expired notices are not claimed as captured. No general BOP, BOE, Junta, or procurement feed was combined into the municipal board capture.

## Planning and other feeds

No reliable continuous municipal planning-project feed was verified, so `proyectos.enabled` is false. The official Junta de Castilla-La Mancha planning registry contains a [record for the PAU of sectors 1 and 2 of Humanes](https://urbanismo.castillalamancha.es/registros/pau/pau-de-los-sectores-1-y-2-de-las-nnss-de-humanes); the published registry entry describes cancellation following a court judgment and is an individual historic register record, not a complete current municipal project inventory. The Ministry's official [Castilla-La Mancha planning summary](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Castilla-La%20Mancha.pdf) lists Humanes with Normas Subsidiarias (1982), but this is a planning reference, not a current projects feed. These links are context only and are not merged with announcements.

`licencias.enabled` and `schedule.enabled` remain false. Missing geocodes are not jittered.

## Parser and reproducibility

`python -m unittest municipio.test_humanes` tests a non-urbanism notice, its published metadata and ISO date, and deterministic multi-page pagination with duplicate removal. The adapter uses the shared Gestiona reader; no local keyword or category filters are applied.
