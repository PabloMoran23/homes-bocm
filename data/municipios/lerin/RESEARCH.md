# Lerín municipal sources

## Notice capture

The official [Lerín electronic notice board](https://sedeelectronica.lerin.es/tablondeanuncios/default.aspx) is the authoritative municipal publication list. The sede home page links to it as “Tablón de Anuncios Electrónico” and offers “Ver todos los anuncios.” The same board exposes:

- [Current notices](https://sedeelectronica.lerin.es/tablondeanuncios/default.aspx)
- [Retired-notice archive](https://sedeelectronica.lerin.es/tablondeanuncios/default.aspx?pub=false), with year and page selectors
- [Official board RSS](https://sedeelectronica.lerin.es/tablondeanuncios/tablon_rss.aspx)
- Individual official notice pages and their attached documents, linked from each list row

The adapter reads the current list, the RSS list, and every archive year/page. It unions records by the board's stable numeric notice ID, then reads each notice detail page for its published code, description, and attachment links. It does not filter by subject or category. The archive's year selector lists 2011–2026; searches for 2011–2023 returned the board's explicit empty-result message. Archive pages with notices were read for 2024, 2025, and 2026.

The board shows an area/category filter with eight options (“Acuerdos y resoluciones municipales,” “Bando,” “Convocatorias y concursos,” “Edictos,” “Empleo público,” “Otras AAPP – Gobierno de Navarra,” “Otras AAPP – Otros,” and “Otros anuncios”). Its public notice rows and individual detail pages do not expose which area is assigned to each notice, so the adapter leaves `categoria` and `procedimiento` empty instead of inferring them from titles. The board does publish the displayed exposure date range, notice code, visible description in some notices, and file links.

### Live capture

Captured through `municipio.anuncios_runner.update` on 2026-12-06, with the manifest output directory set to `evidence/`:

- 182 unique notices: 3 current board notices and 179 archive notices
- 54 HTTP list/feed requests, including Web Forms search and pagination postbacks; 53 reported clicks/postbacks
- 182 detail pages read successfully; no loops, failed pages, or truncation (`complete: true`)
- 182 notices have both publication and end dates, from `2024-01-18` through `2026-11-12`
- 266 attachment links across the captured notice details; 15 descriptions were exposed
- Each record has an absolute public notice URL, a stable `lerin-sedipualba-<notice-id>` ID, and the published notice code where displayed
- New rows are left as `clase: pendiente` by the shared pipeline

Example of a non-urbanism notice retained in the capture: [OFERTA DE EMPLEO CONTRATACIÓN TEMPORAL TECIR](https://sedeelectronica.lerin.es/tablondeanuncios/anuncio.aspx?id=7137), publication date `2024-07-24`.

The live source pages and detail HTML are preserved in `evidence/pages/`; the capture summary is in `evidence/capture.json`, and the runner output/state are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning and other services

The municipal [Plan Municipal page](https://www.lerin.es/plan-municipal/) says the current plan can be consulted through the general SIUN urban-planning viewer. It does not expose a maintained inventory/feed of municipal plan modifications or project records. Therefore `proyectos.enabled` is false; the notice board still captures planning notices alongside every other subject. No public municipal licence register or schedule feed was verified, so those outputs remain disabled. The sede links to the general [Portal de Contratación de Navarra](https://portalcontratacion.navarra.es/) and [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es); these are separate procurement services, not dedicated Lerín notice boards, and are outside this capture. The general [Boletín Oficial de Navarra](https://bon.navarra.es/) is likewise a separate provincial gazette, not a dedicated municipal issue archive.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_lerin` passes. Tests cover a non-urbanism notice, explicit ISO date parsing, and pagination across two archive pages.
