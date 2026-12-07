# Legutio — INE 01058

Research and live capture completed 2026-12-06. The adapter reads the municipal
announcement archive in Spanish and Euskera and the dedicated electronic edict
board for Legutio hosted by the Diputación Foral de Álava. No subject, category,
or date filter is applied. New captures remain `pendiente` for later review.

## Official announcement sources

- [Bandos y anuncios (Spanish)](https://www.legutio.eus/es/ayuntamiento/bandos-y-anuncios)
  — HTTP 200; one exposed archive page with 39 attachment rows. It has no pager
  or separate publication-date column.
- [Bandoak eta Iragarkiak (Euskera)](https://www.legutio.eus/eu/udala/bandoak-eta-iragarkiak)
  — HTTP 200; one exposed page with 35 attachment rows. This is the alternate
  language view of the same official archive. The adapter merges the matching
  notices, retains alternate titles, and keeps both language attachment links.
- [Tablón de Edictos de Legutio (eXperta)](https://udalenegoitza.araba.eus/legutio/web/tablonEdictos.do?entidad=LEGUTIANO&idioma=1&opcion=0)
  — HTTP 200; a public board hosted by Álava. The adapter opens a public session
  and submits the search form with blank filters so the UI's default three-month
  date window does not omit older notices. The result response exposed 8 items
  and no next-page control. The returned items span 2024-08-29 through
  2026-11-29. It exposed 8 expediente values, 7 procedencia values, one explicit
  end date (2026-12-14), and 19 document links. Document links use the public
  `opcion=6&idDoc=…` endpoint. The response has no distinct category value;
  non-empty raw source fields are retained in `metadatos_sede`.

The two municipal language lists yield 39 unique archive notices after
deduplication; the eXperta list adds 8, for 47 unique notices captured. Twenty-six
municipal archive titles include a date, retained as `fecha_indicada` rather
than assumed to be a publication date. Those dates run from 2019-09-30 through
2026-06-01. The eXperta source explicitly labels publication and retirement
dates, so those are captured as `fecha_publicacion` and `fecha_fin`.

The language pages disagree on two dates: the vehicle-tax notice is dated
2024-03-08 in Spanish and 2024-03-18 in Euskera; the occupation-meeting notice is
dated 2024-03-04 in Spanish and 2024-03-24 in Euskera. Both ISO values, source
language, and title are retained. The censo electoral notice has no date in the
Spanish title and 2026-10-13 in its Euskera title; that date is retained as an
alternate indicated date. No date is synthesized from crawl time or from the
notice's subject.

The municipal archive includes non-urbanism material such as plenary notices,
electoral notices, tax notices, subsidies, and employment material. Its entries
are captured without filtering. The eXperta board also includes employment,
tax, and public-information entries. Source categories are left unset where the
source does not expose a distinct category; source procedure/procedencia and
document fields are preserved when supplied.

## Planning output

- [Urbanismo](https://www.legutio.eus/es/servicios-municipales/urbanismo) —
  official municipal planning page. It identifies the current Normas Subsidiarias
  and links the new PGOU's environmental initiation document and Avance.
- [PGOU: Repensemos Legutio](https://www.legutio.eus/es/ayuntamiento/pgou-repensemos-legutio)
  — official process page. The adapter emits one current planning-process record
  at the Avance stage, with the direct Avance document link. The page does not
  provide a dated approval for that Avance or project geometry, so dates and
  coordinates remain null and `publication_ready` is false.

The manifest keeps `proyectos.enabled: true`, `licencias.enabled: false`,
`schedule.enabled: false`, and `geocode.jitter_missing: false`. The municipal
pages provide no verified public granted-licence register.

## Scope decisions and limits

- [Perfil del contratante](https://www.legutio.eus/es/ayuntamiento/perfil-del-contratante)
  links to the separate Basque procurement service. That service is outside this
  municipal-board capture; the link is recorded as a useful route, not a missing
  board feed.
- [BOTHA](https://www.araba.eus/botha/) is the general provincial gazette, not a
  dedicated Legutio issue archive or municipal board. It is not included in this
  capture.
- The site also exposes [Actas y Plenos](https://www.legutio.eus/es/ayuntamiento/actas-y-plenos)
  and [Ordenanzas y Reglamentos](https://www.legutio.eus/es/ayuntamiento/ordenanzas-y-reglamentos).
  They are minutes and consolidated regulation documents, not additional notice
  board lists. Notices about plenary meetings and rules remain included when
  published in the announcement sources above.
- The archive pages expose their listed attachments but do not claim a complete
  historical retention period. Capture is complete for all rows exposed on the
  two archive pages and the public eXperta search response at capture time; the
  record does not claim that these pages contain every historical notice ever
  published by the municipality.

## Capture evidence and validation

Raw page responses and outputs are preserved under
`/home/pablo/.local/state/homes-luna-municipios/jobs/legutio/1/workspace/evidence/`:

- `source_bandos-y-anuncios.html` and `source_bandoak-eta-iragarkiak.html`
- `source_sede-inicial.html` and `source_sede-resultados.html`
- `source_planeamiento.html` and `source_pgou.html`
- `anuncios.jsonl` (47 rows), `anuncios_state.json` (`complete: true`), and
  `proyectos.jsonl` (1 planning-process row)

The live `municipio.anuncios_runner.update` used the manifest with
`manifest._output_dir` set to `evidence/`. It visited both one-page municipal
archive lists, the eXperta board page, and the unfiltered search response; it
returned `status: ok`, 47 rows, and `truncated: false`.

Tests run with
`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_legutio`:
4 tests passed. They cover a non-urbanism notice, explicit dates, both language
archive pages, eXperta metadata and links, archive pagination, deduplication, and
the planning document link without invented dates.
