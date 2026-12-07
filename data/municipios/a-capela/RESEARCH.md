# A Capela — INE 15018

## Official announcement sources

- [Electronic headquarters](https://concellodacapela.sedelectronica.gal/board/) — the official Gestiona notice board. The shared `municipio.gestiona_board.read_board` reader returned all 6 rows currently exposed. The source gave title, publication date, expediente, procedure, original category, description, and a document preview URL where present. It showed no “show more” pager in this capture.
- [Municipal website](https://concellodacapela.es/) — the home page links to the electronic headquarters and identifies its news/publication area. Its dedicated municipal archives are [Bandos municipais](https://concellodacapela.es/categoria/bandos-municipais/), [Consulta pública](https://concellodacapela.es/categoria/consulta-publica/), [Contratación](https://concellodacapela.es/categoria/contratacion/), and [Convocatorias, axudas e subvencións](https://concellodacapela.es/categoria/convocatorias-axudas-e-subvencions/). The adapter reads every post in these archives through the public WordPress API, including all original post categories and attachments linked from post content.
- [Deputación da Coruña municipal directory](https://www.dacoruna.gal/direct/directorio-concellos-intranet) identifies `https://concellodacapela.sedelectronica.gal` as A Capela's sede. No other dedicated A Capela municipal board mirror was found there.

The home page’s dedicated archive set is captured in full, without filtering individual records by title, date, subject, or category. The municipal site's general news/month archives mix events and general news and are not separate official notice boards. The [BOP da Coruña](https://bop.dacoruna.gal/) is a general provincial gazette, not a dedicated A Capela issue archive; it is outside this municipal capture. Independent procurement services are likewise outside scope. They can provide useful onward publication references but are not treated as missing municipal board coverage.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-06. It returned `status: ok`, 17 rows, and `truncated: false`.

- Gestiona board: 6 notices, 1 listing page, 0 “show more” clicks.
- Municipal WordPress archives: 11 posts across 4 API pages (one page per archive): Bandos municipais 2; Consulta pública 3; Contratación 1; Convocatorias, axudas e subvencións 5.
- Total: 17 unique rows. The runner wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; all new rows remain `clase: pendiente`.
- Available publication dates range from 2022-05-31 through 2026-11-19. The e-sede provided its original procedure and expediente fields; WordPress entries preserve category and post date, and provide attachment links when present. Dates are left null if a source record lacks one.
- The six board entries include budget and ordinance notices, a collective agreement, an RPT modification, an economic-financial plan, and a juror-candidate list. The website archive adds civic and administrative publications, including consultation notices and subsidies.

The e-sede home route `/info.0` returned a redirect loop to the direct client request, but the official `/board/` route was publicly accessible and readable. The board capture was non-empty and complete according to its current pager state. Each municipal archive API response reported one page; all reported pages were read. No failed pages or caps occurred.

## Planning and licences

The municipal [PXOM page](https://concellodacapela.es/p-x-o-m/) publishes the currently operative plan and documents, while the Xunta's [SIOTUGA record for the 2014 first modification](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/ACAPELA/documents/27876no001.pdf) exposes an approved planning instrument. These are plan/document references, not a reliable feed of municipal planning cases in progress. Therefore `proyectos.enabled` is false; no project rows or coordinates are fabricated. `licencias.enabled` is false because no complete public granted-licence register was verified. Schedule capture is disabled and missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_a_capela` — 2 tests passed. Tests cover a non-urbanism notice, original metadata and attachment links, and multi-page archive traversal joined with board rows.
- Live `anuncios_runner.update`: 17 notices, 4 WordPress archive pages, 0 truncation.
