# Almendral municipal sources

Research and live capture: 2026-12-06. Official municipal identity: INE `06010`, province Badajoz, Extremadura.

## Notices

The municipal website's [Sede electrónica page](https://almendral.es/ayuntamiento/sede-electronica/) links the official [Almendral Gestiona seat](https://almendral.sedelectronica.es/info.0), and its navigation has a dedicated [Tablón de anuncios page](https://almendral.es/ayuntamiento/tablon-de-anuncios/) / [official board](https://almendral.sedelectronica.es/board/). The board is on the municipal seat host and is read through the shared Gestiona reader. It serves the notice list through a first page and Wicket “Mostrar más” pagination. The reader visited the initial page and made 4 pagination requests; it returned 42 notices and `truncated=false` (complete snapshot).

All 42 rows were retained, across original categories `Anuncios` (32) and `Empleo Público` (10). Original procedure metadata: Contrataciones (20), Subvenciones Solicitadas a Otra Administración (14), Procedimiento Genérico (3), Juzgado de Paz (2), Padrón Municipal de Habitantes (1), Contrataciones Patrimoniales (1), Actuaciones Judiciales (1). Every row has an explicit publication date (range `2025-01-03` to `2026-12-04`, ISO formatted by reader), category, procedure and expediente. None exposes an end date. Each row has an official preview-document URL and stable Gestiona document identity. Capture is in `evidence/anuncios.jsonl`; state in `evidence/anuncios_state.json` records 42 rows, 4 clicks, complete=true. New records remain pending classification.

The seat also exposes a [transparency portal](https://almendral.sedelectronica.es/transparency) and [contractor profile list](https://almendral.sedelectronica.es/contractor-profile-list). The former is a separate transparency/document service, not a second board listing verified here; tender notices already exposed in the official board are included. The independent [Diputación de Badajoz general gazette](https://www.dip-badajoz.es/municipios/municipio_dinamico/inicio/index_inicio.php?codigo=9) and [municipalities procurement service](https://licitacionmunicipios.dip-badajoz.es/) are useful related sources, but neither is part of the municipal board capture. Their records are not used to mark the board incomplete.

## Planning and other feeds

The municipal site publishes dedicated [Plan general municipal](https://almendral.es/ayuntamiento/plan-general-municipal/) and [Proyecto delimitación suelo urbano](https://almendral.es/ayuntamiento/proyecto-delimitacion-suelo-urbano/) pages. Both were opened and returned only their page headings/navigation with no plan text, attachment or document link. No reliable, extractable official planning feed was verified, so `proyectos.enabled=false`. The portal adapter writes no project rows. This is an absence of a verified planning feed, not a claim that no planning instrument exists. Licences are disabled because no public granted-licence register was verified; schedule is disabled because no official machine-readable schedule source was verified.

## Validation

`python -m unittest municipio.test_almendral` passes 2 tests: a non-urbanism employment notice is retained with source date and document URL, and a two-page mocked Gestiona board is fully collected. Live capture was run with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, calling `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`; result: 42 rows, 4 clicks, complete, no capture failure.
