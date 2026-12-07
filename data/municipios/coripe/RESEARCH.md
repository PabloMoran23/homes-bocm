# Coripe municipal capture research

Research and live capture: 2026-12-06. Public read-only HTTP requests only.

## Municipal notices

- The Ayuntamiento site links its **Sede electrónica** to the official Coripe office at [https://sede.coripe.es/](https://sede.coripe.es/). Its navigation exposes **Tablón de anuncios** at [https://sede.coripe.es/tablon-1.0/do/entradaPublica?ine=41035](https://sede.coripe.es/tablon-1.0/do/entradaPublica?ine=41035), a dedicated municipal e-board operated by INPRO. The official Ayuntamiento home is [https://www.coripe.es/es/](https://www.coripe.es/es/).
- The board is an unfiltered listing with its subject selector set to “- TODOS -”. It exposes fields for category (`DescripcionAsunto`), title/summary (`Extracto`), source office (`Origen`), publication date, expiry date, reference and PDF URL (`UrlAnuncio`). Detail documents are served as public PDFs from the same official sede host. `C.Publ.` is blank on the six rows seen.
- Pages visited for the live capture: the initial listing URL above (one page); six linked notice PDF URLs were recorded for downstream access. The listing declared **“Registros: 6, mostrando todos”** and exposed no active next-page link. The adapter follows any exposed next-page links, detects repeats/caps/failures and marks partial results `truncated`.
- Live result: **6 notices, 0 further pages, complete=true**. Metadata present: all six have a municipal reference, title, source category and office, publication date, expiry date, permanent-ID token and source PDF URL. No expediente or separate procedure field is exposed in the live rows; office/origin is retained as published. Dates are normalized from the source date fields:

  | Ref. | Published | Expires | Source category |
  | --- | --- | --- | --- |
  | 412 | 2026-10-28 | 2027-04-30 | ORDENANZAS MUNICIPALES |
  | 411 | 2026-10-28 | 2027-04-30 | ORDENANZAS MUNICIPALES |
  | 410 | 2026-10-28 | 2027-04-30 | ORDENANZAS MUNICIPALES |
  | 371 | 2026-04-10 | 2026-12-31 | Empleo |
  | 330 | 2025-01-03 | 2027-01-04 | ANUNCIOS |
  | 229 | 2022-10-19 | 2030-10-31 | Bandos |

- The live capture retains notices across categories, including employment (ref. 371), and does not apply keyword, category or date filters. The board offers no separate public archive link or expired-notice archive in the navigation or initial list; it reports the currently exposed six records as all records. Thus capture is complete for the board list, but does not claim a historical archive beyond what this public board currently exposes.
- Public evidence saved under the job's `evidence/`: `tablon-inicial.html`, `anuncios.jsonl` and `anuncios_state.json`. The JSONL records retain each source PDF URL and source field values. A direct detail-PDF request was verified to return a PDF when using the board session; document links are generated from each row's official `UrlAnuncio`.
- Useful separate feeds: [Boletín Oficial de la Provincia de Sevilla](https://bopsevilla.dipusevilla.es/) and [Diputación de Sevilla procurement](https://sedeelectronicadipusevilla.es/LicytalSede/jsp/index.faces?cif=P4103500G). These are general provincial/procurement services, not Coripe's dedicated board, and are outside this municipal notice capture. No completeness claim is made for those separate services.

## Planning and other project output

- The Ayuntamiento publishes its current Plan Básico de Ordenación Municipal material at [https://www.coripe.es/es/ayuntamiento/plan-basico-de-ordenacion-municipal/](https://www.coripe.es/es/ayuntamiento/plan-basico-de-ordenacion-municipal/). This municipal inventory exposes **43 linked PDF documents** in the PBOM Fase III gallery / municipal e-board notice. The adapter keeps them as normal project/planning output with source URLs; it does not infer a publication date or geometry, and sets `publication_ready: false` and `geometry_status: unavailable`.
- An older dedicated Coripe planeamiento archive hosted by Diputación is [https://3web.dipusevilla.es/planeamiento/CD_CORIPE/TR_CORIPE.htm](https://3web.dipusevilla.es/planeamiento/CD_CORIPE/TR_CORIPE.htm). It describes the Texto Refundido de the Normas Subsidiarias, definitively approved 2004-06-04, and links the text and plans. This is a useful historical planning mirror, separate from the current PBOM document inventory.
- Licencias, schedules and geocoding are disabled. The inspected sources did not expose a complete public register of granted licenses, a reliable execution schedule, or reliable coordinates for each project document. Missing coordinates are not synthesized.

## Validation

- `python -m unittest municipio.test_coripe` passes (2 tests).
- Tests preserve a non-urbanism employment category and documented dates, and exercise a two-page board listing through the `BoardResult` reader contract.
- Live `municipio.anuncios_runner.update` completed with output directory set to `evidence/`: `status=ok`, `rows=6`, `clicks=0`, `truncated=false`.
