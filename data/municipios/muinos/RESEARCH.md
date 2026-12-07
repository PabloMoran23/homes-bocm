# Muíños — INE 32051

Research and live captures verified on 2026-12-06. Announcement capture includes
the official electronic notice board and the municipal site's exposed notice
archives. The shared Gestiona reader is used for the seat; the adapter unions it
with the official municipal pages and preserves stable source/document IDs.

## Notice sources

- [Official electronic notice board](https://concellomuinos.sedelectronica.gal/board/)
  — HTTP 200. One page was read. The official table explicitly says
  “Non se atoparon elementos”; there were 0 board rows and no “Mostrar máis”
  control. The response is preserved at `evidence/board-live.html` and its
  response metadata at `evidence/board-live-response.json`.
- [Municipal competitions and examinations index](https://www.concellomuinos.com/concursos-y-oposiciones)
  — HTTP 200, no individual documents on the index. It links the listed year and
  employment archive pages below. All 10 linked archive pages loaded and all
  linked municipal PDFs were retained, without filtering by title or date.
- [Municipal news: Bandos | Anuncios](https://www.concellomuinos.com/noticias)
  — HTTP 200. The gallery reports six slides, but its server HTML exposes only
  three distinct images. Those three image links are captured; the missing three
  slides mark the aggregate announcement state truncated. The HTML does not
  provide titles or dates for these images beyond their file names.

The employment archive returned 173 municipal PDF records. Per-page counts:

| Official archive page | PDF records |
| --- | ---: |
| [Bolsa de empleo 2020–2021](https://www.concellomuinos.com/bolsa-de-empleo-20-2021) | 36 |
| [Bolsa de empleo 2022](https://www.concellomuinos.com/bolsa-de-empleo-2022) | 19 |
| [Oposiciones 2021](https://www.concellomuinos.com/oposiciones-y-concursos-21) | 23 |
| [Oposiciones 2021 (archive)](https://www.concellomuinos.com/copia-de-oposiciones-y-concursos-2021) | 8 |
| [Oposiciones 2022](https://www.concellomuinos.com/copia-de-oposiciones-y-concursos-2022) | 6 |
| [Oposiciones 2023](https://www.concellomuinos.com/oposiciones-y-concursos-2023) | 9 |
| [Oposiciones 2024](https://www.concellomuinos.com/oposiciones-y-concursos-2024) | 11 |
| [Oposiciones 2025](https://www.concellomuinos.com/oposiciones-y-concursos-2025) | 30 |
| [Oposiciones 2026](https://www.concellomuinos.com/oposiciones-y-concursos-2026) | 6 |
| [Oferta extraordinaria de empleo](https://www.concellomuinos.com/oferta-empleo-p%C3%BAblica-extraordinaria) | 25 |

Four PDF titles have explicit date prefixes, normalized in the capture as
2024-05-20, 2024-05-29, 2024-06-27 and 2024-07-10. No dates are assigned to
other archive documents. Source titles/category metadata are retained as shown;
`Outros` is preserved when present in the title metadata. The employment archive
does not expose expediente numbers or descriptions. Attachment URLs are
preserved for all 176 captured records. `evidence/source-pages/` preserves the
HTML pages used in the capture, and `evidence/live-capture-summary.json` records
the page counts, dates and available fields.

## Planning feed and normal project output

The municipal [Urbanismo page](https://www.concellomuinos.com/urbanismo) links
the official Xunta [SIOTUGA municipal inventory](https://siotuga.xunta.gal/siotuga/inventario).
SIOTUGA exposes the municipality's PXOM and an inventory of planning instruments
that apply to Muíños, so `proyectos.enabled` remains true. The adapter reads the
public SIOTUGA endpoints for territorial instruments and municipal general,
development, historic and rural-settlement plans. The verified response had 4
applicable territorial records, 1 general plan, 0 development plans, 0 historic
plans and 3 rural-settlement delimitations: 8 project rows total. Approval and
DOG dates are retained only when returned by SIOTUGA. No coordinates or geometry
were returned, so coordinates remain null and `publication_ready` is false.
Raw source responses are preserved under `evidence/source-pages/siotuga/`.

The municipal [Proyectos page](https://www.concellomuinos.com/noticias-poyectos)
mixes works, grants and project information; it is not used as a planning
instrument register. The [Ayudas page](https://www.concellomuinos.com/ayudas)
and [Información al ciudadano](https://www.concellomuinos.com/informacion-al-ciudadano)
are explanatory/static pages rather than exposed notice archives. The
[“Anuncios” card](https://www.concellomuinos.com/alquiler-venta-muinos) is
explicitly a private sale/rental space, not municipal publication. The
[Hemeroteca](https://www.concellomuinos.com/hemeroteca) contains old press
clippings. These pages were checked but are not notice-board feeds.

The municipality links the general [BOP de Ourense](https://bop.depourense.es/portal/)
and a separate [State procurement profile](https://contrataciondelestado.es/).
They are not ingested: neither is a dedicated municipal board or municipal issue
archive. This capture does not claim coverage of unrelated provincial-gazette
or procurement feeds.

## Capture and limitations

The live `municipio.anuncios_runner.update` run wrote
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`, with the manifest's
`_output_dir` set to the evidence directory. It captured 176 records: 173
municipal employment-archive PDFs and 3 municipal notice-gallery images. The
official seat board itself was complete and empty; the overall result is
non-empty because the official municipal archives expose notices. Four records
have explicit dates, 173 carry a source procedure/context label, 7 carry a
category, all 176 carry attachment links, and none exposes an expediente or
description. The state is `complete: false` because three of six gallery slides
are not present in the public HTML. No authentication or access-control bypass
was attempted.

Licences remain disabled because no public granted-licence register was
verified. Scheduling is disabled and missing-geometry jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_muinos` — 5 tests passed, including an unrelated-to-urbanism notice, multi-page Gestiona capture, archive records, gallery truncation and planning dates.
- Live announcement capture: `status: ok`, 176 rows, 13 source-page requests, `truncated: true` for the six-slide gallery/server-HTML gap.
- Live SIOTUGA project capture: 8 records, with source responses and `proyectos.jsonl` in `evidence/`.
- No external writes, deployment, GitHub actions or database writes were performed.
