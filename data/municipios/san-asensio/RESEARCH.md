# San Asensio: notice-board research

## Official sources checked

- [San Asensio e-sede, notice board](https://sanasensio.sedelectronica.es/board/): the municipality's own Gestiona board. The live board endpoint returned the official empty-table markup (0 notices, 0 pagination clicks). No archive link was exposed in the board navigation.
- [Shared e-sede for Ábalos, Briones, San Vicente de la Sonsierra and San Asensio](https://mcdesarturisabss.sedelectronica.es/board/): official Gestiona board used as an additional municipal mirror. It returned 21 unique records across two result pages; one “Mostrar más” Wicket request completed successfully. The adapter preserves records naming San Asensio or Davalillo, and notices explicitly for the union of municipalities. It omits records explicitly naming the other municipalities.
- [San Asensio e-sede home](https://sanasensio.sedelectronica.es/info.0): the home route repeatedly redirected in a loop during the live read. Search indexing exposed a “CONVOCATORIA PLENO” home-page teaser dated 28 October, but the page could not be opened to verify its record URL or full date. This is a coverage gap; the accessible board endpoint was checked and did not return that record.
- [San Asensio municipal communication archive on Bandomovil](https://www.bandomovil.com/web.php?municipio=sanasensio): useful municipal news and notices archive. It is a communication feed rather than a dedicated official e-board or gazette, so it is documented here but not merged into the statutory notice-board capture.
- [Boletín Oficial de La Rioja](https://web.larioja.org/bor-portada/bor): the general regional gazette is a useful source for official publications, but is outside this municipal capture. No dedicated San Asensio gazette issue archive was found. Independent procurement services are likewise outside scope.

## Live capture

The requested `municipio.anuncios_runner.update` run used `manifest._output_dir = evidence/`.

- Standalone San Asensio board: 1 page visited; 0 rows; the source itself confirmed an empty table.
- Shared official board: 2 pages visited (initial page plus one “Mostrar más” request); 21 unique rows returned before municipal attribution.
- Captured: 7 rows. Four explicitly name San Asensio, two name Davalillo (the castle and locality are in the municipality of San Asensio), and one concerns the union of the municipalities. Seven records explicitly name Briones, Ábalos or San Vicente and were excluded as other municipalities. Seven remaining shared-board records have no municipality stated in their exposed fields and cannot be safely assigned; they are not silently attributed to San Asensio.
- The 7 captured records all show publication date `2026-07-29`, category `Anuncios`, and procedure `Contrataciones` (one is written `Contrataciones.` in the source). Each exposes an expediente, description and official preview URL. The preview pages exposed a “Descargar una copia” document link for all 7. No end date was shown.
- All captured rows are left `clase: pendiente` by the shared pipeline. The state file records `complete: false` (`truncated: true` from the reader) because seven shared-board records lack a municipality field. The inaccessible home teaser is an additional unverified page.

Capture evidence: [`evidence/anuncios.jsonl`](../../../evidence/anuncios.jsonl) and [`evidence/anuncios_state.json`](../../../evidence/anuncios_state.json).

## Planning coverage

No reliable, separate municipal planning feed was verified. The accessible notice-board records are publications, not a complete planning register. Therefore `proyectos.enabled` is false. Licenses and schedule are disabled; missing-coordinate jitter is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_san_asensio` passes. Tests cover a non-urbanism employment notice, stable source metadata, a multi-page Gestiona response, a failed source, and unresolved municipality attribution.
