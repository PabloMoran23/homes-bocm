# Palas de Rei — INE 27040

## Official notices

- Municipal electronic seat, notice board: <https://palasderei.sedelectronica.es/board/>.
  The page title is “Taboleiro de anuncios”; it exposes document, expediente,
  procedure, category, description and publication date columns. It uses Gestiona,
  so capture is delegated to the shared `municipio.gestiona_board` reader. The
  board is captured without category, subject or date filters.
- Municipal seat home: <https://palasderei.sedelectronica.es/info.0>. Search
  indexing shows its “Taboleiro de anuncios” widget with three latest entries. A
  direct live request redirected in a loop; the underlying `/board/` page remained
  directly accessible and was the full notice list used for capture.
- Municipal site: <https://www.concellopalasderei.es/>. Navigation exposes a
  municipal news feed, contracting profile, and separate information/document
  sections for acts, ordinances, conventions and subsidies (including
  <https://www.concellopalasderei.es/node/2208>). These are not presented as an
  official notice board or a paginated notice archive: news are editorial updates,
  the sections are topical document listings, and procurement has a separate
  service. The general BOP de Lugo and DOG are separate gazettes, not dedicated
  municipal archives, and are outside this board capture.

## Planning and other coverage

- The seat offers urbanism forms in its procedure catalogue, but these are
  applications, not a public register of projects or granted licences.
- The Xunta's official planning registry and document portal contain planning
  instruments affecting Palas de Rei, for example
  <https://territorioeurbanismo.xunta.gal/gl/territorio-e-urbanismo/rexistro-de-ordenacion-do-territorio-e-planeamento-urbanistico/buscador>
  and <https://medioambiente.xunta.gal/ultimos-plans-e-programas-abertos>. No
  reliable complete feed of municipal projects is exposed by the municipality, so
  `proyectos.enabled` remains false. The autonomous registry is useful research
  context but is not merged into board notices. No coordinates are inferred.
- `licencias.enabled`, `schedule.enabled` and `geocode.jitter_missing` are false.

## Capture and test evidence

Live read on 2026-12-06 through `municipio.anuncios_runner.update`, with
`manifest._output_dir` set to this job's `evidence/`:

- Visited the public board page once; it exposed 5 rows and no “Mostrar máis”
  pagination control. Result: 5 records, 0 follow-up clicks, `truncated: false`,
  `complete: true`.
- All five records have an official preview-document URL, title, expediente,
  procedure, original category and description. All have a documented publication
  date; none exposes a publication end date. Dates range from 2026-10-15 through
  2026-12-03.
- The five current notices include four in “Emprego Público” and one in
  “Anuncios” (the water-loss audit notice). No subject/category filtering is used;
  all records are emitted with `clase: pendiente`.
- The board displays current exposed notices and does not expose a public archive
  link or historical-list pagination. Therefore `complete` describes the full
  exposed current board only, not a historical archive. No older record archive
  was found on the municipal seat or as a dedicated municipal mirror.
- Local evidence is in `evidence/anuncios.jsonl` and
  `evidence/anuncios_state.json`.

Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_palas_de_rei` — 2 tests passed, including retention of a non-urbanism notice and pagination with a duplicate row.
