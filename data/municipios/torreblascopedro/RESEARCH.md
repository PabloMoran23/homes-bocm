# Torreblascopedro — INE 23085

Verified live on 2026-12-06. The public municipal notice board returned 12
notices through the shared Gestiona reader. The normal project feed is disabled:
no reliable, current municipal planning inventory/feed was verified. The seat
does expose individual urbanism notices, which are included in the unfiltered
notice capture.

## Official sources and scope

- [Municipal electronic seat](https://torreblascopedro.sedelectronica.es/) —
  identifies the Torreblascopedro seat and exposes a home-page “Tablón de
  anuncios” with recent notices and a “Más publicaciones” control.
- [Official notice board](https://torreblascopedro.sedelectronica.es/board/) —
  public Gestiona board with a searchable listing, document previews and
  Wicket “Mostrar más” pagination. The reader traverses all exposed pages. The
  live board showed 12 notices, newest first, through 2026-10-15. No separate
  historical/archived notice-board link or archive control was exposed on the
  seat or board page during this check.
- [Municipal website](https://torreblascopedro.es/) — official informational
  site with municipal documents, including ordinances and plenary materials;
  it does not expose a dedicated mirror of the current notice board, so these
  unrelated document-library listings are not combined with the board.
- [BOP Jaén](https://bop.dipujaen.es/) — the provincial gazette is a useful
  complementary source and official notices point back to the municipal seat.
  It is a general provincial gazette, not a dedicated Torreblascopedro board or
  issue archive, so it is outside this municipal capture. Independent
  procurement listings are likewise outside scope.

## Capture and metadata

`municipio.anuncios_runner.update` was run with the specified Python environment
and `manifest._output_dir` set to this job's `evidence/` directory. It returned
`status=ok`, 12 rows, one “Mostrar más” click, and `truncated=false`. The saved
state records the official board URL, 12 rows, and `complete=true`; see
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

All 12 board rows had explicit publication dates (2026-10-15 through
2026-12-04); no end dates were shown. The board provided expediente, original
category, original procedure and description for each row, plus a public
preview-document URL. No additional attachment URLs were listed in the board
rows. One title containing literal angle-bracket text in its source title
attribute is imperfectly decoded by the shared reader; its record, official
document link, dates and remaining metadata are retained. The capture does not
invent a replacement title or date.

Notices cover multiple subjects, including employment, subsidies, property
registry, environment and municipal activities; no subject/date/category filter
is applied. As with other Gestiona boards, this is the current public exposure
listing. No expired-notice archive was offered or found, so past removed notices
cannot be claimed as part of this live board snapshot.

## Planning and licences

The municipal site and official seat expose urbanism services and individual
urbanism notices, but the reviewed pages did not provide a reliable structured
planning feed/current project inventory. `proyectos.enabled` therefore remains
false; planning and environmental notices appearing in the full board are still
captured. `licencias.enabled` remains false because no public comprehensive
register of granted licences was verified. `schedule.enabled` and
`geocode.jitter_missing` are false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_torreblascopedro` — 2 tests passed, including a
  non-urbanism employment notice and two-page pagination via mocked Wicket
  responses.
- Live capture: 12 notices, complete, one pagination click; local evidence is in
  `evidence/`.
