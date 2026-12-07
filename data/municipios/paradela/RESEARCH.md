# Paradela — INE 27042

## Official sources checked

- [Sede electrónica: municipal notice board](https://paradela.sedelectronica.es/board/) — official Gestiona board; `GET` returned HTTP 200 on 2026-12-06. The shared Gestiona reader found one notice with no “Mostrar más” pagination: **ANUNCIO PORCENTAXE PERDAS DE AUGA NA REDE DE ABASTECEMENTO**, expediente `3/2024`, procedure `Abastecemento de Augas`, category `Anuncios`, publication date `2026-01-14`. The reader requested the initial board page and made 0 AJAX pagination requests.
- [Municipal archive: Procesos de selección](https://www.paradela.es/gl/procesos-de-selecci%C3%B3n) — public municipal archive linked from the official website navigation. HTTP 200, one page visited, 49 linked public documents captured and deduplicated by canonical document URL. The labels explicitly date all 49 entries, from `2023-02-03` through `2026-11-12`; the capture preserves each label, document URL and source page. The archive exposes no pagination links in the live page.
- [Municipal news archive](https://www.paradela.es/gl/novas) — official paginated news archive (14 pages currently exposed). It contains general news as well as occasional bandos, but is not identified as a notice board or gazette, so it is recorded as a useful reference rather than treated as a second publication register. The separately linked selection archive is included because it is a dedicated publication list.
- [Municipal urbanism page](https://www.paradela.es/gl/node/105) links to the [Xunta PXOM inventory for Paradela](http://www.planeamentourbanistico.xunta.es/siotuga/inventario.php?inv=1&idconcello=27042), and states that the Pleno definitively approved the “Plan de Sectorización del Sector Industrial A” on `2013-05-30`. These are adopted planning instruments, not a live feed of urban-planning projects in process. No reliable active-project feed was verified, so `proyectos.enabled` is false. No granted-licence register was verified.
- [Municipal profile of the contractor](https://www.paradela.es/gl/node/88) is linked from the municipal site, but its current navigation destination is not treated as an announcements board. General provincial BOP issues and standalone procurement services are outside this municipal capture; the municipal board and dedicated municipal employment archive are included.

## Capture and coverage

Live capture ran on `2026-12-06` through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to the supplied `evidence/` directory. Result: `status=ok`, 50 notices, `truncated=false`, 0 Gestiona AJAX clicks, and `complete=true`. The union contains 1 Gestiona board record and 49 municipal selection-archive documents. All 50 have an explicit publication date and an absolute HTTPS document URL. Board metadata includes category, procedure and expediente; selection-archive entries retain the displayed publication category, title/date label, document link and source page. The archive does not publish an expediente or procedure field in its index, so these are left empty.

The live board showed no additional pages or archive link. The adapter checks every exposed page URL on the selection archive and marks results truncated on an inaccessible page or when its 30-page cap is reached. The currently exposed selection archive is a single page; past board notices not exposed by either source cannot be recovered from this capture. The municipal general news archive and current adopted planning instruments remain useful links, but are not conflated with the municipal notices register or an active planning-project feed.

Evidence files from the required local capture are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_paradela` — 4 tests passed. Tests cover a non-urbanism Gestiona notice, shared-reader pagination, multi-page archive traversal, stable dates and union deduplication.
- Live `anuncios_runner.update` returned 50 notices with `complete=true`.

`licencias.enabled`, `schedule.enabled`, and `geocode.jitter_missing` are false; new notices remain pending classification in the shared capture pipeline.
