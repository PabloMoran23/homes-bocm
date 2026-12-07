# Mejorada (Toledo) — INE 45097

## Official notice sources

- Official electronic office: https://mejorada.sedelectronica.es/ — HTTP 200; it identifies itself as the Sede Electrónica de Mejorada and links its notice board.
- Official municipal notice board: https://mejorada.sedelectronica.es/board/ — HTTP 200, Gestiona `AdvertisementBoardListPanel`; the live shared reader captured 2 notices in its first page. The response exposed no “Mostrar más”/pagination control and no archive or historical-board link. The board currently represents its published/current public list; no separate public archive was found in the office navigation.
- Notice documents: https://mejorada.sedelectronica.es/preview-document/96361f76-73c2-4fec-80ed-017dc971e435 and https://mejorada.sedelectronica.es/preview-document/7543edef-bb7c-495d-ac11-652d860870f7. These are the official preview links supplied by the board.
- The general Boletín Oficial de la Provincia de Toledo is available at https://bop.diputoledo.es/webEbop/ but is not ingested: it is a general provincial gazette, not a dedicated Mejorada board/archive. Example municipal BOP issues can be found through its search, but they are outside this municipal capture scope. The office board itself is the verified municipal source.

## Live capture

Captured 2026-12-06 using `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. Result: `status=ok`, 2 rows, 0 pagination clicks, `truncated=false` and `complete=true`. Pages visited: the board's first page only; the Gestiona reader did not find a next-page control. No capture gap was reported by the reader. An archive was not offered by the verified municipal office pages, so historical notices outside the live board cannot be claimed as covered.

Both notices retain their source ID/document UUID, absolute official preview URL, title, explicit publication date, expediente, source procedure, original category and description. The source date is 2026-11-11 for both. The available category is “Anuncios”; procedures are “Aprobación o Modificación de Ordenanza Fiscal Reguladora” and “Modificaciones Presupuestarias”. The notices concern (1) initial approval of a modification to the water-supply fee ordinance, expediente 239/2026, and (2) initial approval of a budget transfer modification, expediente 240/2026. Neither row has an explicit end date or attachments beyond its preview-document URL. They remain `clase: pendiente` for the shared classification pipeline. Evidence files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

No reliable official municipal planning/project feed was verified. The official sede exposes an urban-planning application procedure, which is not a published planning feed; urbanism notices, if posted, are nevertheless captured with every other board item. Therefore `proyectos.enabled=false`. Licences and schedule are disabled, and missing geocodes are not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mejorada` — 2 tests passed. Tests cover a non-urbanism notice with original metadata and a two-page reader result.
- Live `anuncios_runner.update` — 2 notices, complete response as reported above.
