# Siruela: municipal notices and planning feed

## Official notice sources

- [Gestiona electronic notice board](https://siruela.sedelectronica.es/board/): primary live board. Captured with the shared `municipio.gestiona_board.read_board` reader, which follows the Wicket “Mostrar más” control when present. Source documents use stable Gestiona UUIDs and direct preview URLs.
- [Municipal website notice board](https://siruela.es/tablon.php): official town website hosted by Diputación de Badajoz. Its default list exposes `Corte de agua`, dated 2021-04-19, linking to [the notice detail](https://siruela.es/ver.php?pag=118). The page has title/date search inputs but exposes no pagination or complete archive endpoint. The adapter captures the visible list and marks the result truncated because the historical search space cannot be enumerated from the public page.
- [Siruela's dedicated BOP notice page](https://siruela.es/bop.php): a Siruela-specific index of municipal Badajoz provincial-gazette notices, with direct links to each [official BOP document](https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=165233&FechaSolicitada=202611130000). It is included as a dedicated municipal mirror; this is not a crawl of the general BOP.

## Live capture

Ran `municipio.anuncios_runner.update` on 2026-12-06 using the requested local interpreter and `manifest._output_dir = evidence/`. The captured files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Gestiona board: 1 page visited, 0 “Mostrar más” clicks, 2 notices. Both include direct document URL, title, expediente, procedure, original category, description, and publication date. Publication dates: 2026-06-26 and 2026-12-04. No end dates were exposed.
- Legacy town tablón: 1 page visited, 1 visible notice; title and publication date available (2021-04-19), plus its detail URL. No expediente, category, procedure, description, attachment, or end date was exposed in the list/detail page.
- Dedicated BOP index: 1 page visited, 20 notices. The index supplies title, BOP reference, date and direct official document URL. Dates range from 2026-02-03 to 2026-11-13. The index exposes no next-page/archive control; its 20-row list and the legacy board's search-only history mean older coverage is not verifiable. The capture therefore reports `truncated: true` and retains all 23 retrieved records.
- All new records are `clase: pendiente`; no categories or notices are filtered. The BOP list itself does not provide a separate editorial category, procedure or expediente field.

The home page also links to [BOP announcements](https://siruela.es/bop.php), [the Diario Oficial de Extremadura](https://doe.juntaex.es/) and the [Diputación de Badajoz](https://www.dip-badajoz.es/). Only the Siruela-specific BOP index is included; the general DOE/BOP feeds and procurement service are not municipal dedicated archives and are outside this capture.

## Planning and other feeds

No reliable, current and exhaustively queryable municipal planning-project feed was verified. The notice capture retains planning announcements when published, but those notices are not a project inventory, so `proyectos.enabled` is false. No public register of granted licences was verified (`licencias.enabled: false`). The schedule is disabled and missing coordinates are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_siruela` passes. Tests cover a non-urbanism notice, BOP parsing, Gestiona pagination, and the deduplicated multi-source union.
