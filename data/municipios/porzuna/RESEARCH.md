# Porzuna: sources and coverage

## Official announcement sources

- [Official Gestiona notice board](https://porzuna.sedelectronica.es/board/): public municipal board, read with `municipio.gestiona_board.read_board` through the adapter. The reader uses the session bound “Mostrar más” request, not `?page=N`.
- [Municipal Tablón de Anuncios archive](https://porzuna.es/tablon-de-anuncios/): dedicated official archive with numbered archive pages and individual notice pages. All numbered pages and their linked posts are included without filtering by title, category, subject, or date.
- The archive detail pages expose title, JSON-LD publication/modification dates, body text, categories where present, and linked attachments. Gestiona records include the fields exposed by the board, such as document URL, title, expediente/procedure/category/description and explicit publication/end dates.

These are municipal sources and are combined with stable source-specific IDs. Cross-source duplicate notices are merged when the title and explicit publication date match or the same attachment is linked; the related source URL is retained. The capture also saves the raw archive and post HTML in `evidence/porzuna-source/`.

The general [Boletín Oficial de la Provincia de Ciudad Real](https://www.dipucr.es/) and the separate Vortal procurement service are useful official links but are not dedicated municipal notice boards or municipal issue archives, so they are not included in this capture. No dedicated Porzuna mirror hosted by the Diputación was identified. No access denial was observed for the two captured sources.

## Live capture

The local read through `municipio.anuncios_runner.update` wrote to `evidence/` by setting `manifest._output_dir` to that directory. The capture returned `status: ok`, `complete: true`, and no truncated source. It visited the initial Gestiona board plus one “Mostrar más” continuation (10 records), and all 15 numbered municipal archive pages plus their 145 linked post details. The union contains 155 unique records: 10 from Gestiona and 145 from the website archive. All 155 expose an explicit publication date, spanning 2025-01-13 through 2026-12-04; 105 records have a document/attachment link. `clicks: 16` comprises the single Gestiona continuation and 15 archive pages. Source snapshots are saved under `evidence/porzuna-source/`; the capture state and JSONL are in `evidence/`.

The parser test uses two archive pages and includes a non-urbanism notice (a public notice about temporary road closures) to guard against subject filtering and verify pagination.

## Planning and other switches

The municipal [Obras y Urbanismo page](https://porzuna.es/servicios-porzuna/obras-y-urbanismo/) links to the official [transparency record for the Plan de Ordenación Municipal](https://porzuna.sedelectronica.es/transparency/206263be-ea20-4d52-859b-847e69108f9e/), which exposes the POM documents. The normal project output contains this verified instrument. Its publication date is taken from the municipal record’s BOP 190 reference (3 October 2018), and approval date from the official notice (17 April 2018); no project geometry is supplied or inferred. The page does not provide a public register of individual building licences, so `licencias.enabled` is false. `schedule.enabled` and missing-coordinate jitter are also false.
