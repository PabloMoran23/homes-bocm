# Selaya: research and capture coverage

Capture checked on **2026-12-06** using the public, read-only municipal sources below. The two notice sources are combined and deduplicated by normalized title and publication date. All 42 captured rows remain `clase: pendiente` for the shared classification pipeline.

## Notice sources

### Electronic notice board

- Official [Sede Electrónica](https://sedeselaya.simplificacloud.com/) links to the [Tablón de edictos complementario](https://sedeselaya.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/Externos/ASP/enlacesPortada/EnlacesPortadaSede.asp?enlacePortada=tablon). The seat is an ABSIS public application hosted on `simplicant01.simplificacloud.com`; capture opens the seat first to establish its public session.
- The current board list exposed **2 records on 1 list page**. No next-page control was present. Both detail pages were opened and captured. The rows contain the published title, publication date, issuer/procedencia, original document type, end date where shown, and PDF and XML download links.
- The board also exposes “Búsqueda avanzada.” The unfiltered public search view was requested, but the live response contained an application error and no result table. Its HTML is preserved as `evidence/selaya-absis-advanced-search.html`. The active board list remains readable; however, the public archive/search view could not be verified and may contain records outside the current list.
- Current records observed:
  - `Control de altas en el Censo Electoral cerrado a 01/10/2026`: publication `2026-11-09`, end `2026-12-08`, issuer `Oficina del Censo Electoral`, type `Padrón`.
  - `Exposición de la lista definitiva de candidatos a jurados`: publication `2024-12-19`, end `2026-12-31`, issuer `Audiencia provincial de Cantabria`, type `Anuncio`.
- The board is expressly described as complementary. Both records are captured because they are present on Selaya's official board, regardless of issuing body or subject.

### Municipal “Noticias” archive

- The municipality exposes an all-post [Noticias archive](https://aytoselaya.org/noticias/) with a “Cargar más” control. Its public [WordPress posts API](https://aytoselaya.org/wp-json/wp/v2/posts?per_page=100&page=1&_embed=1) exposes the archive records and `X-WP-TotalPages` pagination metadata. No category, subject, or date filtering is applied.
- Visited the archive HTML page, category API (`https://aytoselaya.org/wp-json/wp/v2/categories?per_page=100`), and the one API result page (`per_page=100`, page `1`). The API reported **40 posts**, **1 page** at capture; their published dates span `2020-12-28` to `2026-11-30`.
- All posts are retained, including bandos, subsidies, employment/rules notices when published, events and other municipal posts. The parser preserves the original WordPress category, published and modified dates, rendered description/excerpt, permalink, and links to files in the post body.
- Captured category counts: `Noticias` 24, `Fiestas` 5, `Bandos` 5, `Subvenciones` 4, `Impuestos, tasas y canon` 3, `Becas y ayudas` 2, `Padrón` 1, `Anuncio` 1.

## Live result and evidence

- The required `municipio.anuncios_runner.update` run wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: **42 deduplicated records** (40 archive posts + 2 board notices), `complete: false`, `truncated: true` because the advanced board search failed.
- Source evidence under `evidence/` includes the ABSIS public home, list and failed advanced-search HTML, both board detail pages, the municipal archive HTML, category JSON, and the complete 40-post API response. Board-linked attachment URLs are retained in the JSONL records; the post archive parser retains each linked upload URL.
- The capture date range is `2020-12-28` through `2026-11-30`. Source dates are emitted as ISO `YYYY-MM-DD`; no missing publication dates or inferred dates were added in this run.
- Deterministic parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_selaya` — 3 tests passed, including a non-urbanism Padrón notice, attachments/date metadata, multi-page archive traversal, and a page-cap truncation case.
- Partial coverage: the advanced board search failed to return a result table, so older/unlisted board records could not be ruled out. No second Selaya-specific public board/archive mirror was found. The reader marks results truncated for this failed view; it still retains all rows from the readable current board and the independent municipal archive. It also marks pagination caps/loops, missing API page counts, and advertised-versus-parsed count mismatches as truncated.

## Planning and other municipal pages

- The official [Normativa urbanística page](https://aytoselaya.org/ayuntamiento/normativa-urbanistica/) identifies the municipal Normas Subsidiarias as approved on `1997-06-24` and published in the BOC on `1997-10-30`, and links to the regional [AUCAN planning archive](https://www.territoriodecantabria.es/urbanismo/aucan). It also describes the CESR as definitively approved on `2014-03-31` and published in the BOC on `2014-06-25`, with its document set linked on the municipal page.
- These are reference documents, not a reliable, refreshable inventory of active planning cases or notices. Therefore `proyectos.enabled: false`; no planning feed or coordinates are inferred. `licencias.enabled: false` because no public register of granted licences was verified. `schedule.enabled: false` and `geocode.jitter_missing: false`.
- The seat also links a [Perfil de contratante](https://sedeselaya.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/Externos/ASP/enlacesPortada/EnlacesPortadaSede.asp?enlacePortada=perfilcontratante), which is a separate procurement service. The [Boletín Oficial de Cantabria](https://boc.cantabria.es/) is a general regional gazette. These are useful external references, but neither is a dedicated Selaya notice mirror or issue archive, so they are not reported as missing coverage for this municipal capture.
