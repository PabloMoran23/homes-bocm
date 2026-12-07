# Marinaleda municipal sources

Capture reviewed: 2026-12-06. INE code `41061`; Sevilla, Andalucía.

## Official notices

The municipal homepage links its **eTablón** to the official electronic edict board. It is operated by INPRO, the provincial information technology company, on the municipality's own dedicated board URL:

- Homepage and eTablón link: https://marinaleda.es/es/
- Dedicated board: https://sede.marinaleda.es/tablon-1.0/do/entradaPublica?ine=41061
- Official electronic headquarters: https://sede.marinaleda.es/opencms/system/modules/sede/elements/secciones/index

The board loads its default `- TODOS -` subject selection and shows **Registros: 3, mostrando todos**, page 1. I read the full exposed list and checked the date search with a broad 2000–2030 range; it returned the same three records. No separate public historical/archived notices list or archive control was offered on the board. The available date filter therefore did not expose a distinct archive. This is coverage of the official current board; historical notices that have expired and are no longer in this list are not exposed by the verified interface.

Live `municipio.anuncios_runner.update` capture wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. It visited 1 board page (0 additional pages/clicks), captured 3 unique notices, and reported `truncated=false` / `complete=true` for the exposed list. Counts and source metadata:

| Board reference | Original subject | Origin | Published | Expiry | Notice |
| --- | --- | --- | --- | --- | --- |
| 517 | Publicidad en Tablón | ALCALDÍA | 2026-10-26 20:02:16 | 2027-02-14 | [PBOM, EAE and health impact assessment initial approval notice](https://sede.marinaleda.es/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=RklMRSM0MTA2MSM1MTc=) |
| 502 | PADRONES | TESORERÍA | 2026-06-29 08:59:50 | 2026-12-29 | [IAE 2026 collection notice](https://sede.marinaleda.es/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=RklMRSM0MTA2MSM1MDI=) |
| 501 | PADRONES | TESORERÍA | 2026-06-29 08:55:37 | 2026-12-29 | [Municipal tax and fee roll notice](https://sede.marinaleda.es/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=RklMRSM0MTA2MSM1MDE=) |

The official site also links the provincial BOP, BOJA, and an electronic procurement service. The general BOP is a separate publication, and procurement is a separate service; neither is a dedicated municipal notice board/archive, so they are not included in this capture. The eTablón is the Diputación-hosted dedicated municipal mirror and is included. The parser follows exposed page links, deduplicates by board reference, preserves original subject and origin, and marks a later-page failure, loop, or page cap as truncated. The present live list did not have multiple pages; pagination is covered by the deterministic adapter test.

## Planning documents / normal project output

The municipal Transparency → Publicidad Activa page exposes a grouped **Urbanismo** document inventory:

- Inventory: https://marinaleda.es/es/transparencia/publicidad-activa/
- Urbanismo category: https://marinaleda.es/es/busqueda/?formCategoryFilter=/sites/marinaleda/.categories/temas/urbanismo/&formTypeFilter=pm-text-advanced

The official inventory was reachable (HTTP 200) and the adapter extracted 51 named PDFs under the municipality's `Informacion-Urbanistica-y-Medio-Ambiente` document path. The manifest keeps normal project output enabled and separate from notice capture. These are document inventory entries, not geocoded projects or a claim of publication dates; no dates or coordinates are inferred. Geometry is unavailable and records are not publication-ready. The PBOM public-information edict above is captured separately as a notice.

No public licencias register or publication schedule was verified. Licencias and schedule are disabled; missing-coordinate jitter is disabled.

## Validation

- `python -m unittest municipio.test_marinaleda`: 2 tests passed using the requested local virtualenv interpreter.
- Live `anuncios_runner.update`: `status=ok`, 3 rows, 0 pagination clicks, `truncated=false`.
