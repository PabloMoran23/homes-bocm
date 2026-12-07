# El Fondó de les Neus / Hondón de las Nieves

## Official sources checked

- The [municipal website](https://www.fondoneus.es/) links its “Tablón de Anuncios” to the [Gestiona notice board](https://fondoneus.sedelectronica.es/board/). The [sede home](https://fondoneus.sedelectronica.es/info.0) points to the same board. This is the municipal publication source configured for capture.
- The board page presents a general list with document, expediente, procedure, category, description and publication date columns. It exposes no “more publications” control or separate archive link. The reader returned all five rows on its first page. A `?page=1` check returned the same page and is not used as pagination. No additional municipal board or dedicated municipal gazette mirror was exposed by the official site navigation checked.
- The municipal [transparency portal](https://fondoneus.sedelectronica.es/transparency) is a transparency document catalog, not a second notice list. The [municipal regulations and plans page](https://www.fondoneus.es/el-ayuntamiento/normativa-municipal/) links [Normas Subsidiarias](https://www.fondoneus.es/download/183632/) and static zoning/alignment maps from its [plans section](https://www.fondoneus.es/el-ayuntamiento/normativa-municipal/planos/); these are planning reference documents, not a current register/feed of planning cases or projects. Therefore `proyectos.enabled` is false and no ordinary project output is produced.
- The municipal website also links the general [Boletín Oficial de la Provincia de Alicante](http://sede.diputacionalicante.es/consultas-bop/) and independent [Public Sector Procurement Platform](https://contrataciondelestado.es/). Neither is captured: the former is a general provincial gazette and the latter a separate procurement service. The “EDICTO BOP Y TABLÓN ANUNCIOS” record is captured from the municipal board itself.
- No public archived-notices listing was offered on the board or linked from the municipal site. The capture is complete for the currently exposed active board list; this does not assert historic archive coverage.

## Capture and metadata

Live read on 2026-12-06 via `municipio.anuncios_runner.update`, with `manifest._output_dir` set to `evidence/`:

- Board: `https://fondoneus.sedelectronica.es/board/`
- Pages read: 1; Gestiona “Mostrar más” clicks: 0; rows: 5; `truncated: false`; state `complete: true`.
- All five records retain their official preview-document URL, title, source publication date, expediente, procedure, category and description. Dates are ISO-normalized from the documented board dates (range 2026-11-09–2026-11-27). Categories captured: Empleo Público (3), Presupuesto (1), Anuncios (1). All remain `clase: pendiente` for later classification.
- Read evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The board confirms that notices are openly readable. Its current list includes notices unrelated to urbanism (including employment and budget notices), confirming that the capture must remain unfiltered. No attachment links are present in the board row data beyond the official preview-document pages.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_fondo_de_les_neus` passes both deterministic tests: a non-urbanism employment notice retains its official category/date/link, and a synthetic two-page Gestiona response is read to completion without duplication. The live runner capture returned `status: ok`, 5 rows and no truncation.
