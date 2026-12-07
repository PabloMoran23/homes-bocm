# Soto de la Vega: municipal sources

## Notice capture

The capture uses the shared Gestiona reader and combines it with the two dedicated publication archives on the Ayuntamiento website. All records remain pending classification. The sources are:

- [Official electronic notice board](https://aytosotodelavega.sedelectronica.es/board/): one listing page, 4 notices. The reader reached the end of the listing (`clicks: 0`, `truncated: false`). All four records have an ISO publication date, title, expediente, category, procedure, description and official preview-document URL. Dates range from `2026-06-01` to `2026-11-27`; the source did not give end dates.
- [Bandos archive](https://www.aytosotodelavega.org/bandos/): 56 notices across pages 1–7 (9, 9, 9, 9, 9, 9 and 2 records). The site's “Cargar más” link points to page 8, which was fetched and returned no records or further link. All 56 cards have a date and a post URL; 14 have an excerpt and all include a linked source image. Dates range from `2020-01-14` to `2026-03-27`.
- [Boletín Informativo archive](https://www.aytosotodelavega.org/boletines/): 10 bulletin issues across pages 1–2 (9 and 1 records). The site's “Cargar más” link points to page 3, which was fetched and returned no records or further link. All 10 cards have a date and issue URL; 7 have an excerpt and all include a linked source image. Dates range from `2008-01-12` to `2021-12-12`.

The combined, URL-deduplicated output contains 70 records with 70 unique IDs and URLs: 4 Gestiona notices, 56 bandos and 10 bulletin issues. Original categories are kept (`Anuncios`, `Empleo Público`, `Bandos`, `Boletín Informativo`); the Gestiona procedures are retained where supplied. The separate archive cards do not expose expedientes or procedure fields. No dates were inferred. The reader reported `complete: true` and `truncated: false`.

The active Gestiona board did not expose a history/archive link. The Ayuntamiento's dedicated Bandos and Boletín Informativo archives were both traversed to the terminal empty page. The municipality's general [news listing](https://www.aytosotodelavega.org/noticias/) was reviewed but is not a dedicated notice board or gazette. A general provincial gazette and separate procurement services were outside this municipal capture.

Live output and source-page evidence are in `evidence/`: `anuncios.jsonl`, `anuncios_state.json`, `proyectos.jsonl`, and HTML snapshots in `source_pages/` for the board, the urbanism page, all eight Bandos page requests and all three bulletin page requests. The live `municipio.anuncios_runner.update` returned `status: ok`, `rows: 70`, `clicks: 9`, `truncated: false` on `2026-12-06`. The planning adapter returned one inventory record with 49 document links.

## Planning output

The municipal [Información Urbanística](https://www.aytosotodelavega.org/informacion-urbanistica/) page identifies the applicable Normas Urbanísticas Municipales, links the Junta de Castilla y León's [archive of current planning](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=166), and publishes the review of the municipal norms, expediente `266/2023`, with 49 linked municipal PDF documents. This is a verified planning feed, so `proyectos.enabled` remains true and the adapter emits one current planning-inventory record with those documents and the Junta archive link. The page does not provide an explicit publication date for that record; its date fields remain empty. No project geometry was verified.

Licences and schedule are disabled, and missing-coordinate jitter is false. No municipal licence-grant register was verified.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_soto_de_la_vega` passed all 4 tests. Tests cover planning-feed parsing, a non-urbanism tax notice, pagination in the shared Gestiona reader and pagination of the municipal Bandos archive.
