# Rois — INE 15074

Verified live on 2026-12-07 using public, read-only HTTP requests. The municipal
notice capture returned 85 notices with no failed pages or caps. All captured
rows remain `clase: pendiente` for the shared classification pipeline.

## Official notice sources

- [Rois electronic seat, Galician board](https://sede.rois.gal/sxc/gl/informacion/tablon/index.html)
  — the seat's official public notice board. The Diputación da Coruña directory
  lists [sede.rois.gal as Rois's electronic seat](https://entidadeslocais.dacoruna.gal/).
  The board says it shows the latest 100 notices and provides a date-range search
  for older notices. Public notice detail pages contain category headings,
  publication dates, expediente references in some cases, and attached source
  documents.
- [Spanish board mirror](https://sede.rois.gal/sxc/es/informacion/tablon/index.html)
  — the archive search returned the same 85 document IDs as the Galician board;
  captured as a mirror and deduplicated by the source document ID.
- [Rois electronic seat homepage](https://sede.rois.gal/) links to this board,
  its transparency portal, and the contractor profile. The profile points to
  the separate [Spanish public procurement service](https://contrataciondelestado.es/),
  and the seat links to the general [BOP A Coruña](https://bop.dacoruna.gal/).
  Those are separate services, not municipal-board mirrors, and are not included
  in this capture.
- The municipal [news and updates site](https://www.rois.gal/es/actualidade/)
  republishes some notices but is a news feed, not a second complete official
  notice board. No additional dedicated municipal notice list was found.

## Live notice capture

Ran `municipio.anuncios_runner.update` with the loaded Rois manifest's
`_output_dir` set to the requested `evidence/` directory. The adapter fetched
both date-range archive searches, all numbered pages 1–10 in each language, and
the 85 deduplicated notice detail pages: **107 pages/requests**, **85 notices**,
`truncated: false`, `complete: true`. No keyword, category, or date filtering
was applied; the broad archive query is 1900-01-01 through 2099-12-31. The
normal lists and archive yielded the same notice IDs.

Captured publication dates range from **2021-04-22** through **2026-11-27**.
Original category counts were: Selección de persoal 33, Emprego 16,
CONTRATACIÓN PERSOAL 11, Urbanismo 8, INTERVENCIÓN 7, Medio Ambiente 4, and
one each for Subastas, Padrón de habitantes, Tributos, Convocatoria asemblea
monte veciñal, Xulgado de Paz, and Axudas e subvencións. All 85 records have a
title, publication date, and category. The detail pages exposed 216 attachment
links across all 85 records; 42 records exposed an expediente and 12 exposed
additional descriptive text. Fields absent from the source remain empty.

The seat does not state a guaranteed historical retention start date or expose
a total-record counter. The capture covers everything returned by the offered
date search and numbered lists at capture time; the oldest currently exposed
record is dated 2021-04-22. This retention limit is a source limitation, not a
failed page in the live capture.

## Planning and licences

- Xunta de Galicia's [SIOTUGA planning inventory](https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES)
  returns the Rois (INE 15074) general plan: “Plan xeral de ordenación
  municipal”, approval date 2002-01-21, status “Planeamento xeral non adaptado á
  LOUG”. The [Rois inventory view](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=15074)
  is linked by that row. The normal project output retains this one verified
  plan record. The inventory row does not expose project geometry, so
  `publication_ready` is false and no coordinates are inferred.
- No reliable public municipal register of granted licences was verified;
  `licencias.enabled` is false. `schedule.enabled` and
  `geocode.jitter_missing` are also false.

## Evidence and validation

- `evidence/anuncios.jsonl`: 85 pending-classification notice rows.
- `evidence/anuncios_state.json`: complete capture, 107 source page requests.
- `evidence/proyectos.jsonl`: one SIOTUGA general-plan record.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_rois`
  — 2 tests passed. Tests cover a non-urbanism employment notice, two-page
  pagination, attachment and expediente extraction, and the SIOTUGA plan row.
