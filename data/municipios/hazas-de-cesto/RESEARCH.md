# Hazas de Cesto — INE 39031

Live research and capture completed 2026-12-06 (UTC). Public, read-only HTTP
requests only.

## Official notices and coverage

- [Gestiona notice board](https://hazasdecesto.sedelectronica.es/board/) — HTTP
  200. The shared Gestiona reader confirmed the site's explicit “No se han
  encontrado elementos” empty-table state: 0 current notices, 0 pagination
  clicks, complete for that board at capture time.
- [Municipal Bandos y Anuncios archive](https://aytohazasdecesto.es/anuncios/) —
  HTTP 200. This official town hall page exposes two tables (76 displayed rows,
  with repeated entries across the tables) and no pagination/next-page link. The
  adapter captured 42 distinct notices after stable-ID deduplication, dated
  2018-07-26 through 2026-11-24. All 42 have an explicit publication date; 40
  distinct notices have attachment links (42 total attachment links), and 2
  notices have no attachment on the archive page. Five source rows explicitly
  include expediente identifiers in their titles; these are preserved in the
  `expediente` field. The page supplies no separate category, procedure, end
  date, or description fields. No subject or date filters are applied.
- Notices from the populated municipal archive are returned even when the
  separate live Gestiona board is empty. The two sources are unioned and
  deduplicated. The runner wrote 42 rows with `clase: pendiente`,
  `truncated: false`, and `complete: true`.

Scope is the municipality's own board and archive. General provincial gazette
and independent procurement feeds are separate services, not municipal board
mirrors, and are not represented as a capture gap. The town hall's [Perfil del
Contratante](https://aytohazasdecesto.es/perfil-del-contrante/) is a useful link
for procurement notices outside this capture.

## Planning and licences

The official [Normas subsidiarias page](https://aytohazasdecesto.es/normas-subsidiarias/)
is a verified municipal planning-document inventory. It identifies the
municipality's Normas Subsidiarias and links 11 official documents: the plan
memory, land-use regime, and classification/road/infrastructure plans for
Beranga, Hazas de Cesto, and Praves. The normal project output contains one
instrument record with those 11 document links. The page does not document an
approval/publication date or provide feature geometry, so dates and coordinates
are null and `publication_ready` is false. No granted-licence register was
verified; licences and scheduled capture remain disabled.

## Extraction and evidence

The live capture visited the Gestiona board once, the municipal archive once,
and the planning page once. The archive had no exposed next-page link; the
adapter follows same-site next-page links if later offered, detects loops and
marks failures/caps as truncated. An archive page with no parsed rows is treated
as incomplete, not as evidence of an empty archive. Public source HTML and
runner output are preserved in the job's `evidence/` directory:
`gestiona-board.html`, `municipal-anuncios-archive.html`,
`normas-subsidiarias.html`, `anuncios.jsonl`, `anuncios_state.json`, and
`proyectos.jsonl`.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_hazas_de_cesto`
passes 3 tests: a non-urbanism employment notice, a two-page archive with a
board/archive union, and planning-document/date semantics. A live call to
`municipio.anuncios_runner.update` with `manifest._output_dir` set to this
job's `evidence/` directory returned `status: ok`, 42 rows, and no truncation.
