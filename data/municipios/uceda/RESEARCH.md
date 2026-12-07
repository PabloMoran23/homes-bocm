# Uceda research and capture

## Official sources

- [Sede Electrónica de Uceda: Tablón de anuncios](https://uceda.sedelectronica.es/board/)
  is the public Gestiona (`espublico`) board. The live endpoint returned HTTP
  200 and an empty results table with the message “No se han encontrado
  elementos”. It has columns for document, expediente, procedure, category,
  description and publication date. There was no “Mostrar más” control or
  archive selector in the response. The shared Gestiona reader is used for
  this source as required.
- [Ayuntamiento de Uceda: Actualidad](https://aytouceda.es/actualidad/) is an
  official municipal publications list with five archive pages and links to
  each full post. It contains municipal notices such as employment results,
  subsidies, plenary notices and electoral information alongside other
  municipal publications. The adapter captures the full list and all post
  pages without filtering by title, category or date. It unions this mirror
  with the Gestiona board and deduplicates matching notices by title and
  explicit publication date while retaining both source URLs. This is the
  official municipal mirror used when the current legal board is empty.
- The [official municipal homepage](https://aytouceda.es/) links to the seat,
  ordinances, transparency and meeting records. The latter are separate
  information repositories, not other notice-board listings. No reliable
  public municipal planning inventory was verified.
- `https://uceda.sedelectronica.es/info.0` was tried as an alternate seat
  landing page but direct automated access repeatedly redirected (HTTP 302).
  It was not needed to read the public board.
- The [Boletín Oficial de la Provincia de Guadalajara](https://boletin.dguadalajara.es/boletin/)
  is useful for Uceda-related provincial publications. It is the general
  provincial gazette, not a Uceda-dedicated gazette or mirror, so it is outside
  municipal capture. No dedicated Uceda issue archive hosted by the Diputación
  was found.

## Live local capture

Ran `municipio.anuncios_runner.update` with the loaded manifest and
`manifest._output_dir = evidence/` on 2026-12-05. The combined result was
`status: ok`, 50 rows, `truncated: false`, `complete: true`.

- Sources/pages: one Gestiona board page (confirmed empty); five Actualidad
  archive pages; 50 individual post pages. Total: 56 successful source pages.
- Pagination: four Actualidad archive transitions; no Gestiona AJAX clicks.
- All 50 posts had an explicit publication date, from 2025-09-26 through
  2026-12-04, and a description. There were 36 attachment links. The source
  does not expose structured expediente or procedure fields for these posts.
- Categories as published: actualidad (40), plenos (2), actualidad/festejos
  (2), actualidad/plenos (2), actualidad/cultura (1), actualidad/deporte (1),
  empleo (1), actualidad/empleo (1). Categories are metadata only; no category
  was used to filter capture.
- The only coverage caveat is that the current Gestiona board itself had no
  live notices and exposed no historic archive selector. The separate
  municipal Actualidad archive was fully read. No failed pages, loops or caps
  occurred.

The runner output is preserved in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. Raw pages are preserved as
`evidence/source_board.html`, `evidence/source_home.html`, and
`evidence/source_actualidad_page_1.html` through
`evidence/source_actualidad_page_5.html`.

## Other feeds

`proyectos.enabled` is false because no reliable public municipal
planning/project feed was found; planning mentions within announcements remain
captured with the rest of the publication list. `licencias.enabled` and
`schedule.enabled` are false, and `geocode.jitter_missing` is false.

## Regression test

`municipio/test_uceda.py` uses fixed in-memory pages. It verifies all pages are
read through multiple Gestiona AJAX results and the municipal publication
archive, retains an employment notice alongside other subjects, deduplicates a
notice mirrored across the two sources, and preserves explicit dates and
attachment links. Run with:

```sh
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_uceda
```

All three tests pass.
