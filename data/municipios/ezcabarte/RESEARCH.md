# Ezcabarte: notice capture research

Capture reviewed on 2026-12-06 using public, read-only HTTP requests.

## Official sources

- [Sedipualb@ electronic notice board](https://sedeelectronica.ezcabarte.es/tablondeanuncios/) is linked from the municipality's [official electronic seat](https://sedeelectronica.ezcabarte.es/). Its public current-notice listing offers all areas: Acuerdos y resoluciones municipales, Bando, Convocatorias y concursos, Edictos, Empleo público, Otras AAPP – Gobierno de Navarra, Otras AAPP – Otros, and Otros. The HTML list displayed two currently exposed announcements. Both detail pages and their four document links were public. The board links a [public RSS feed](https://sedeelectronica.ezcabarte.es/tablondeanuncios/tablon_rss.aspx); it contained the same two records and was unioned with the board list by notice ID.
- The municipality's ANIMSA-hosted [Spanish official announcements archive](https://ezcabarte.animsa.es/anuncios/) and [Basque archive](https://ezcabarte.animsa.es/eu/anuncios/) are official municipal publications linked from the electronic seat. Both archives exposed page 1 and page 2; page 2 had no next link. Nine unique notices were found after deduplicating the language versions. The archive exposes individual notice pages with their published body text. The visible original categories include Acuerdos y resoluciones municipales, Edictos, and Otros; two entries had no category displayed. The archive includes a public tender notice and municipal financial/administrative notices, which were retained without subject filtering.

## Pages visited and capture result

- Current board list: `https://sedeelectronica.ezcabarte.es/tablondeanuncios/`
- RSS: `https://sedeelectronica.ezcabarte.es/tablondeanuncios/tablon_rss.aspx`
- Current notice details: `https://sedeelectronica.ezcabarte.es/tablondeanuncios/anuncio.aspx?id=28330` and `https://sedeelectronica.ezcabarte.es/tablondeanuncios/anuncio.aspx?id=24277`
- Archive listings: `https://ezcabarte.animsa.es/anuncios/`, `https://ezcabarte.animsa.es/anuncios/page/2/`, `https://ezcabarte.animsa.es/eu/anuncios/`, and `https://ezcabarte.animsa.es/eu/anuncios/page/2/`
- All nine individual archive notice pages discovered in those listings were opened for their text and attachments. Their canonical Spanish URLs are retained in `evidence/anuncios.jsonl`.

The live `municipio.anuncios_runner.update` capture wrote 11 rows to `evidence/anuncios.jsonl`; `evidence/anuncios_state.json` reports `complete: true`, `rows: 11`, and four archive listing pages visited. This is the union of two currently exposed Sedipualb@ notices and nine archived ANIMSA notices. Dates were recorded only when explicitly presented: the active board dates are 2026-11-09 through 2026-12-09 and 2026-06-11 through 2026-12-31; the archive publication dates run from 2018-11-14 through 2024-02-28. The current notice details provide announcement codes and two document links each. Archive records provide title, original category when shown, and notice text; no attachment links were present in their pages. Captures are left pending classification.

## Coverage limits and other feeds

No access failures or pagination gaps occurred in the public board, RSS, or the two archive languages. The public Sedipualb@ list is the current-publications list; its RSS contains the same two currently exposed items. The municipal archive is the public historical list found and captured. The archive's oldest exposed record is dated 2018-11-14; this report does not claim that a publication before that date never existed.

The general [Boletín Oficial de Navarra](https://bon.navarra.es/) is a province-wide gazette, not a dedicated Ezcabarte issue archive, so it is outside this municipal capture. Independent procurement feeds are also outside scope; procurement-related notices present on the municipal board/archive remain included. The official sources reviewed did not provide a reliable, complete planning/project register. For that reason `proyectos.enabled` is false. Licences and schedule capture are disabled, and missing geocodes are not jittered.
