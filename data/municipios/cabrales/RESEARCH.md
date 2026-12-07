# Cabrales: official notice capture research

## Sources and scope

- Current official electronic notice board: <https://cabrales.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx>.
- Official board detail pages use `https://cabrales.sedelectronica.e-ayuntamiento.es/tablondeanuncios/anuncio.aspx?id=…`; each captured record links to its detail page and its available document links.
- The board is SEDIPUALBA, not Gestiona. `municipio.adapters.cabrales:CabralesAyuntamientoAdapter` reads the whole exposed listing and each notice detail. It does not filter by subject or category.
- Official home page: <https://www.cabrales.es/> links to the electronic seat and separately to its “BOPA, legislación y anuncios oficiales” resources. BOPA is a general Principado gazette and is not included as a municipal feed. The home page also links to the municipal procurement profile at <https://contrataciondelestado.es/>; this independent procurement service is outside the municipal board capture.
- The seat links to its prior public notice board (before 14 April 2026): <https://cabrales.sede.e-ayuntamiento.es/action/custom?method=enter&page_index=1>. Its historic publication search page is <https://cabrales.sede.e-ayuntamiento.es/informacionpublica/infopublica.action?edictos=1>. During research this endpoint loaded, but returned “No se ha encontrado ninguna publicación” without records. This means older notices could not be verified or included; captures remain marked truncated pending an archive query mechanism or successful public results.

## Live capture

Run on 2026-12-06 using `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/`.

- Current list pages visited: 1 (`/tablondeanuncios/default.aspx`); no pagination control was exposed in the returned listing.
- Notice detail pages visited: 16, one for each listed notice. Captured 16 unique records, deduplicated by the stable SEDIPUALBA publication identifier.
- Publication dates explicitly shown: 2026-05-19 through 2026-12-02. Each row also supplies the displayed end date, converted to ISO format.
- Metadata in the 16-record live output: title, stable ID, source document ID, official notice URL, publication and end dates, detail text, attachment links, and pipeline capture/classification fields. The detail pages did not expose consistently labeled expediente, category, or procedure fields in the current HTML. Original titles and all detail/attachment links are retained.
- A non-urbanism item, “INCIDENCIAS TDT” (2026-11-17), was present and captured, along with employment, grants, budget, election, energy and other subjects. No topic/date/category filtering is applied.
- State: `evidence/anuncios_state.json` says `complete: false`; `evidence/anuncios.jsonl` has 16 rows. The archive gap above makes the union partial. Failures to load individual details would also set truncated.

## Planning and other feeds

No reliable, structured municipal planning feed with an attributable publication inventory was verified. The website has a general urbanism section and the seat has planning-related individual notices, which are included in the all-subject announcement capture; these do not constitute a reliable project feed. Therefore `proyectos.enabled: false`. `licencias.enabled` and `schedule.enabled` are false, and missing geocodes are not jittered. The general BOPA and separate procurement profile are useful links, but are not dedicated municipal notice-board mirrors and are outside this capture.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabrales` passes 2 deterministic tests, including a non-urbanism notice and next-page link parsing.
