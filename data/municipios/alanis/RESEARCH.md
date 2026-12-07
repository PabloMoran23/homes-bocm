# Alanís (41002) — source research

## Official notice feeds captured

The Ayuntamiento's [Servicios Electrónicos page](https://www.alanis.es/ayuntamiento/mas-informacion/prueba-de-gerardo/) links the municipal sede at <https://sede.alanis.es> and identifies the notice board as <https://portalag.dipusevilla.es/tablon-1.0/do/entradaPublica?ine=41002>. The sede's own [Tablón de anuncios](https://sede.alanis.es/tablon-1.0/do/entradaPublica?ine=41002) resolves to the same electronic edict application hosted by the Diputación. Both hosts were read as separate official mirrors and deduplicated by municipal reference.

The board is the default, unfiltered public listing. It exposed 15 records, with pagination showing records 1–10 on page 1 and 11–15 on page 2. Both pages were visited on each mirror (4 board pages total). There is no separate archive tab or archive URL exposed in the public listing; the search form has optional date, category and text fields, which are left empty in the capture. The default listing includes all its published categories, including entries posted by other administrations on Alanís's dedicated board.

The municipal site also exposes two official **Bandos** indexes: [Bandos under Municipio](https://www.alanis.es/municipio/noticias_0001/) and [Bandos under Ayuntamiento → Gobierno](https://www.alanis.es/ayuntamiento/gobierno/bandos/). Each listed the same three notices. The reader visited both indexes and the three linked notice detail pages, then deduplicated the union. These are separate records from the 15 edicts; the same subject may be present in both official feeds.

The municipal site also has a specific [Inventario de Caminos Públicos page](https://www.alanis.es/municipio/tablon-de-anuncios/) with an initial-approval announcement and four linked materials (memory, cartography, plenary agreement and its specific BOP item). This is one standalone municipal publication rather than a paginated feed; it is included as a notice with its explicit agreement date, while `fecha_publicacion` remains empty because no publication date is given. The general BOP is not crawled.

## Live capture evidence and observed metadata

Live read-only capture ran on 2026-12-06 through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to `evidence/`. Result: 19 deduplicated records, `truncated: false`, `complete: true`, all marked `pendiente` by the shared pipeline. The evidence folder contains `anuncios.jsonl`, `anuncios_state.json`, `alanis-capture.json`, and the raw HTML for each visited source page. The capture log records HTTP status and response size for every page.

| Feed | Pages visited | Distinct notices | Documented dates and metadata |
|---|---:|---:|---|
| Electronic edict board, sede mirror | 2 | 15 before cross-source deduplication | All 15 have publication date and expiry date, ISO-normalized. Published dates: 2023-07-11 through 2026-12-01. Original category: 13 `Bandos`, 2 `Otras Administraciones`. Each has a reference, origin when supplied, permanent-document identifier and direct official announcement/PDF URL. |
| Electronic edict board, Diputación mirror | 2 | Same 15 records | Same records and metadata; IDs deduplicate against the sede mirror. |
| Ayuntamiento Bandos indexes | 2 listing pages + 3 details | 3 | All 3 list dates (2026-02-23 or 2026-09-23) and descriptions. One detail record exposes a matching document link. No expiry date or procedure is stated on these pages. |
| Public-roads inventory publication | 1 | 1 | The page says the initial plenary approval was on 2025-03-26; this is stored as `fecha_acuerdo`, not publication date. Four named document links are retained. |

The union has 19 records. Employment, public budget, local holidays, unauthorized works, electoral information, municipal organization, the public-roads inventory, notarial notices and other entries were retained without subject filtering. One board row is explicitly employment-related (`Empleo` appears as its origin); categories and origin labels are preserved exactly as published. `procedimiento` is left empty where the source does not provide it. Explicit expediente text in a title is retained as `expediente`; the board's numeric `Referencia` remains separate.

The Bando detail pages can render a shared document link outside the notice-specific text. The adapter only retains a document link when its visible file title shares a specific term with the bando title, avoiding attribution of a different notice's document. All source content is treated as untrusted data.

## Coverage limits and adjacent services

The electronic board's public default view exposes 15 entries across its two pages. No separate historical archive was linked or exposed in this view. The optional filters were not used to select the capture. If the authority later exposes a distinct archive endpoint or pages outside this default listing, it should be added and crawled; the current result should then be marked partial until covered.

The municipal services page also links to the general [Boletín Oficial de la Provincia de Sevilla](https://bopsevilla.dipusevilla.es) and the [state procurement platform](https://contrataciondelestado.es/). They are separate provincial/procurement services, not Alanís's dedicated board or a dedicated municipal issue archive, so they are not included in this capture. Their links are useful for broader research.

## Planning and other datasets

The official [transparency indicator for urban planning](https://transparencia.alanis.es/es/transparencia/indicadores-de-transparencia/indicador/50.-Esta-publicado-el-Plan-General-de-Ordenacion-Urbana-PGOU-y-los-mapas-que-lo-detallan.-00013/) links the new Plan Básico de Ordenación Municipal site at <https://pbom.alanis.es/>. During this research its DNS name did not resolve, so no current, reliable PBOM publication feed could be verified. The Diputación's [Alanís PGOU document repository](https://3web.dipusevilla.es/planeamiento/pgoualanis/08PGai.htm) exposes the historical PGOU documentation and its initial-approval stage, but not a current notice feed. Therefore `proyectos.enabled: false`; no planning capture or inferred project dates are emitted. Revisit the PBOM source when it becomes publicly reachable.

No public granted-licence register or municipal schedule source was verified. `licencias.enabled` and `schedule.enabled` remain false, and `geocode.jitter_missing` is false.
