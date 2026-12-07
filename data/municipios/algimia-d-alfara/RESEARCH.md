# Algímia d'Alfara municipal capture

## Official sources

- [Electronic notice board](https://algimiadealfara.sede.dival.es/tablondeanuncios/default.aspx) on the municipality's Sedipualb@ e-office, hosted by Diputació de València. The e-office homepage links to this board as “Tablón de Anuncios Electrónico”. This is the primary official municipal notice board.
- [Official RSS mirror](https://algimiadealfara.sede.dival.es/tablondeanuncios/tablon_rss.aspx), linked from the board as “Suscripción RSS”. It was read and unioned by stable announcement ID with the board pages.
- Each notice's public detail page is linked by the board. It provides the notice title, publication/exposure data, announcement number and any attached files.
- The board's area selector offers Contratación, Desarrollo Local, General, Hacienda Local, Padrón de Habitantes, Patrimonio, Recursos Humanos, Secretaría, Servicios Sociales and Urbanismo. The crawler leaves it at “Todas las áreas”; it does not filter by subject or date.

The official [municipal homepage](https://www.algimiadealfara.es/) has separate “Avisos” and “Actualitat” sections. “Administració electrònica” links to the Sedipualb@ board. The homepage sections are general municipal communications/news, not a second official notice-board or gazette listing, so they are not treated as notice-board mirrors. Useful links include the [home page](https://www.algimiadealfara.es/) and its [news archive](https://www.algimiadealfara.es/noticias). The homepage's “Perfil del Contractant” points toward procurement information; the separate procurement feed is outside this board capture.

## Capture behavior and results

Adapter: `municipio.adapters.algimia_d_alfara:AlgimiaDAlfaraAdapter`.

Live run: `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/`, read-only HTTP GETs and the public ASP.NET page-selector POST. Captured 2026-12-06.

- Board listing: 2 pages visited (30 rows on page 1, 13 on page 2; 1 page change).
- RSS: 1 feed read, 20 items; all RSS IDs were unioned with listing results and duplicates collapsed.
- Detail records: 43 public notice pages read, one for each distinct notice ID.
- Result: 43 unique notices, 43 explicitly documented publication dates from `2022-01-19` through `2026-12-04`; 38 have an end-of-exposure date, all 43 have one or more attachment links, and 5 expose a non-empty description. IDs use the stable Sedipualb@ announcement number scoped to INE 46030.
- The source detail pages do not expose an individual area/category or procedure field. These are left absent rather than inferred from the board's area filter. The published titles, announcement numbers, source URLs, dates, attachments and descriptions are retained where exposed.
- Runner state reported `complete: true`, `truncated: false`, 43 rows. No page, detail or RSS request failed during this capture.

The public listing offers a page selector and the linked RSS feed, but no public historical archive/month selector was exposed in the board page. It also links “Obtener certificados de publicación” (`?pub=false`), which is a certificate service rather than an archive listing. The capture therefore covers all listings the board currently exposes, not withdrawn notices no longer listed. No separate reliable municipal planning/project inventory was verified; planning notices (including PGOU amendments) remain included in the all-subject notice capture. General BOP/DOGV issues and standalone procurement notices are separate services, not dedicated municipal-board mirrors.

## Validation

- `python -m unittest municipio.test_algimia_d_alfara`: 3 tests pass, including a non-urbanism notice and the two-page listing parser.
- Live output is preserved at `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` for this job.
