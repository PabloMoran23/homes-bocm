# Belver de Cinca municipal publication coverage

## Official sources

- [Sedipualba municipal electronic notice board](https://belverdecinca.sedipualba.es/tablondeanuncios/): current public notices, with individual notice pages and attached files. The [public retired-notice archive](https://belverdecinca.sedipualba.es/tablondeanuncios/default.aspx?pub=false) exposes an all-years selector (2011–2026), a search/filter form, and a year selector. The [RSS feed](https://belverdecinca.sedipualba.es/tablondeanuncios/tablon_rss.aspx) duplicates the current board listing; the adapter uses the full listing as the authoritative source.
- [Municipality website's own Tablón de anuncios](https://www.belverdecinca.es/tabl%C3%B3n-de-anuncios): a separate public archive under Actualidad. Its current listing exposes 13 items and its pager is disabled, so all currently exposed entries were read. Every entry links to an official municipal article page.
- The [municipal home page](https://www.belverdecinca.es/) links to the Sedipualba e-sede, and the municipal site's [Actualidad page](https://www.belverdecinca.es/actualidad) links to the legacy Tablón. These confirm the official relationships between both feeds.

The municipal website also links to the [Perfil del Contratante](https://contrataciondelestado.es/). That is a separate procurement service rather than a dedicated municipal notice-board mirror, so it is recorded as a useful link but not captured here. The general [Boletín Oficial de la Provincia de Huesca](https://www.dphuesca.es/boletin-oficial-de-la-provincia) is likewise outside this municipal-board capture. The official Aragón [SIUa planning system](https://www.aragon.es/urbanismo/siua) is a spatial planning viewer/data service, not a feed of municipal project records; planning notices published on the municipal board are included without filtering.

## Capture and metadata

Live read-only capture via `municipio.anuncios_runner.update` on 2026-12-06 wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Captured 57 unique notices: 44 Sedipualba notices (6 currently exposed plus 38 retired notices) and 13 notices from the municipality website archive.
- Sedipualba archive years were queried individually for every year offered (2011–2026). Retired notices were found in 2023 (1), 2024 (4), 2025 (21), and 2026 (12); the remaining exposed years returned empty lists. The web archive's pagination controls were disabled at capture time.
- The capture visited 76 source responses: current board listing (1), archive landing page (1), year-filtered archive results (16), municipal website archive listing (1), and 57 notice/article detail pages. The result state reports `complete: true` and 57 rows.
- All 57 entries expose a publication date in source content. The documented dates span 2006-03-01 through 2026-12-02. The Sedipualba notices also expose an end-of-exposure date in the listing (44 dates total); the old website articles do not expose an end date.
- The Sedipualba detail pages expose stable notice numbers, titles, publication dates, and attachment links (two per notice in this capture). The municipal website archive exposes stable asset IDs, titles, publication dates, article descriptions, and original category when present (one category, “Última hora”). The sources do not publish expediente or procedure metadata in these list/detail views; those fields are left absent. No dates, procedure, or category have been inferred.
- The non-urbanism archive and active notices were retained, including employment, sports/culture, public information, and municipal infrastructure notices. No topic, category, or date filtering is applied.

## Coverage limits

No retrieval failures, access denials, loops, or page caps occurred in the live capture (`truncated: false`). The Sedipualba site does not provide an archive beyond its exposed years, and the municipality's legacy archive only exposes its current 13-item listing with disabled pagination. New notices beyond those public interfaces will be picked up on later captures. No separate municipal-hosted BOP issue archive or other official mirror was found; the BOP general archive is intentionally not represented as a municipal board feed.

The project feed remains disabled because SIUa is a viewer/dataset for plans rather than a reliable list of municipal project records. `licencias.enabled`, `schedule.enabled`, and `geocode.jitter_missing` remain false as required.
