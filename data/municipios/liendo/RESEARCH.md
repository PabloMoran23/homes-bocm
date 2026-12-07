# Liendo — INE 39036

## Official notice sources

- [Official electronic headquarters](https://liendo.sedelectronica.es/) — the homepage exposes the municipal notice board and links to the board page.
- [Municipal notice board](https://liendo.sedelectronica.es/board/) — official Gestiona board, read with `municipio.gestiona_board.read_board`; it paginates through the session-bound “Mostrar más” control.
- [Plenary activity board view](https://liendo.sedelectronica.es/board/9755bc62-f59b-11de-b600-00237da12c6a/) — the official site labels this “Actividades del pleno”; it is a category view, not a separate general historic archive. The general `/board/` view returned notices dated 2011 through 2026. No separate all-notices archive control was exposed in the board or homepage checked.
- The homepage also links to the [official transparency portal](https://liendo.sedelectronica.es/transparency), [contractor profile](https://liendo.sedelectronica.es/contractor-profile), and specific [ordinances board](https://liendo.sedelectronica.es/board/97521486-f59b-11de-b600-00237da12c6a/). The ordinances board is a dedicated category view of the same official notice system, not an additional general notice feed. The separate procurement service and general [Boletín Oficial de Cantabria](https://boc.cantabria.es/) are outside municipal notice capture scope.

## Planning feed

- [Official municipal PGOU page](https://aytoliendo.org/ayuntamiento/plan-general-de-ordenacion-urbana/) links to the named Plan General de Ordenación Urbana and its official PDFs (information, ordering, regulations, catalogue, and processing documents). This is a verified current planning-document inventory, so `proyectos.enabled` remains true. It contains no reliably published approval date in the index page and no project geometry; dates and coordinates are not inferred. Output marks `publication_ready: false` and `geometry_status: unavailable`.
- The [official BOC definitive approval notice](https://boc.cantabria.es/boces/verAnuncioPartesAction.do?idAnuBlob=257383&orden=1) provides background validation of the plan, but the BOC is a general provincial gazette and is not included in the municipal notice capture.

## Live capture and coverage

Live read on 2026-12-06 using the required local environment and `municipio.anuncios_runner.update`, with manifest output directed to the provided `evidence/` directory. The shared reader visited the initial board page and made 3 Wicket “Mostrar más” requests (4 list responses total), returning 64 unique notices with `truncated: false`. All rows were retained regardless of category: Anuncios 20, Ordenanzas y reglamentos 16, Órganos de gobierno 10, Empleo Público 9, Urbanismo 5, and Bandos 4. All 64 published dates were provided by the source and span 2011-11-02 through 2026-11-11. Each row provided expediente, procedure, original category, description, title and an official document-preview URL. Evidence files: `anuncios.jsonl`, `anuncios_state.json`, `proyectos.jsonl`, and `planning_state.json` in `evidence/`; the state records 3 clicks, 64 rows and `complete: true`.

The public general board exposes 64 entries, including records dating back to 2011; it did not expose a separate historic archive control in the checked navigation. The capture covers the complete list returned by the shared reader, with no reader cap or failed page. The homepage, board and linked official planning inventory responded publicly. No access denial was encountered. The PGOU parser captured one plan record with 50 linked municipal PDFs; the page did not document an approval date or provide geometry.

## Validation

Deterministic `unittest` cases cover a non-urbanism notice, multi-page Gestiona traversal, original source metadata and planning document extraction. Project geometry remains unavailable; licences and scheduled capture are disabled, and missing-coordinate jitter is false.
