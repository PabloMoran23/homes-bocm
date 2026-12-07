# Puebla de Obando: source research

## Official notice sources

- [Official Gestiona notice board](https://puebladeobando.sedelectronica.es/board/): read with the shared `municipio.gestiona_board.read_board` reader. Live response contained 2 notices in its current view, with no “Mostrar más” continuation.
- [Municipal website notice archive, page 1](https://www.puebladeobando.es/tablon.php?ini=0): dedicated archive listing 33 older notices. Pagination exposed four result pages (`ini=0`, `ini=10`, `ini=20`, `ini=30`); all four were visited. Each notice detail page linked from those listings was also fetched (33 detail pages).
- The site’s “next five” and “last” controls can point at offsets that do not return notice rows. The crawler follows numbered page links only, avoiding these non-page controls. It saw no failed page, repeated page, or configured cap in this capture.

## Capture evidence

Live `municipio.anuncios_runner.update` ran on 2026-12-06 with `manifest._output_dir = evidence/`. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Result: `status=ok`, 35 deduplicated notices, `clicks=5` (the two-source listing total plus four municipal listing pages), `truncated=false`, `complete=true`.
- The 35 rows comprise 2 current Gestiona notices and 33 notices in the municipal website archive. The shared runner stamps the common `fuente=tablon_municipal`; the Gestiona `sede` and UUID IDs, and archive IDs prefixed `puebla-de-obando-web-`, retain source identity.
- All 35 notices have an explicitly documented publication date: current board dates `2026-12-03` and `2026-08-17`; the archive spans 2016, 2017, and 2018. No dates were inferred. The archive detail pages yielded attachment links on 29 rows and descriptions on 31 rows. Gestiona rows retain expediente, original category and procedure, description, document UUID and preview URL.
- Coverage includes non-urbanism material: the board has employment selection bases and IAE collection notices; the archive includes employment notices and ordinance drafts/approvals along with planning, environmental, and other notices. No subject filter is used. New records remain `clase=pendiente`.
- The archive is a historical collection ending in 2018; it is not evidence that the site mirrors every current board announcement. The current Gestiona board is captured separately and unioned with it.

The [general BOP de Badajoz](https://www.dip-badajoz.es/servicios/bop/) and the [State procurement platform](https://contrataciondelestado.es/) are useful related sources, but neither is a dedicated municipal board/archive; they are outside this capture. The municipal board itself is not incomplete for omitting those feeds.

## Planning output

The municipality’s [official PGM notice page](https://www.puebladeobando.es/ver.php?pag=160) identifies the Plan General Municipal and links its provisional approval document at [OneDrive](https://1drv.ms/u/s!Atvd52HSI3rAmld-0FcOKHDkroXu). The normal project output is enabled and emits one PGM inventory record with that document link. This is a verified planning feed, but the page provides no parcel geometry or GIS layer; `publication_ready` is false and no coordinates are assigned. Licences and schedule are disabled; missing-coordinate jitter is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_puebla_de_obando` passes. Tests cover a non-urbanism employment notice, explicit date parsing, multi-page archive traversal, and union with the Gestiona result.
