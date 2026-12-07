# Lopera — INE 23056

## Official announcement sources and scope

- Primary source: [Lopera municipal e-board](https://lopera.sedelectronica.es/board/).
  This is the dedicated official municipal Gestiona notice board, with public,
  unauthenticated GET access. The manifest enables announcements and points to
  this exact board URL. The Lopera adapter uses the shared `gestiona_board`
  reader for the Wicket session and row parsing, with an additional completeness
  guard for ambiguous AJAX pagination.
- Official municipal site board page:
  [Tablón de Anuncios](https://www.lopera.es/ayuntamiento-de-lopera/ayuntamiento/tablon-de-anuncios/).
  It is a dedicated link/mirror to the e-board, not a separately enumerated
  notice list. A direct GET during this run returned HTTP 202 with a CAPTCHA
  challenge (230 bytes); it did not provide a usable second notice list. The
  primary e-board remained publicly accessible. The official site's indexed
  page identifies the same e-board as its notice source.
- The general BOP Jaén and independent Perfil del Contratante/procurement feed
  are separate services, not dedicated municipal-board or issue-archive mirrors,
  and are excluded from this capture. They may be useful for other workflows.

No public archive list was exposed on the board response. `?page=1` returned
the same 33,624-byte page and same five rows, so it is not pagination. The
Gestiona `info.0` route redirected in a loop during the live check, so its
generic archive/authentication route could not be verified in this run; the
previous review's finding that it requires electronic identification remains
the only archive evidence. No authenticated access was attempted. This leaves
historical announcements outside the public current board as a documented
coverage gap; the current board was captured in full as exposed.

## Capture and independent corroboration

On 2026-12-05, `municipio.anuncios_runner.update` ran with the loaded manifest's
`_output_dir` set to the workspace `evidence/` directory. Result: `status=ok`,
5 notices, 0 pagination clicks, `truncated=false` (`complete=true`). The shared
reader reported no “Mostrar más” pager on the initial board response.

An independent, separate unauthenticated HTTP GET to the board returned HTTP
200, the same final URL, and 33,624 bytes. Parsing this separately fetched raw
HTML produced five rows with the same stable document IDs and titles as the
runner output. The independently fetched source HTML and comparison metadata
are preserved in `evidence/lopera_independent_board.html` and
`evidence/lopera_independent_capture.json`; the runner output is in
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The five records (all with title, stable host/document ID, absolute preview URL,
expediente, procedure, category, description, and explicit publication date)
are:

| Publication date | Title | Category | Expediente |
| --- | --- | --- | --- |
| 2026-11-27 | EDICTO 857 | Anuncios | 1035/2026 |
| 2026-11-23 | DECRETO 2026-0471 [Resolución PR/2026/99 - Incoación del Expediente de Baja por Inscripción Indebida de un habitante en el Padrón Municipal de Habitantes] | Anuncios | 945/2026 |
| 2026-11-20 | 8. Anuncio Listado Definitivo Admitidos y Excluidos y Convocatoria Comisión de Selección | Empleo Público | 748/2026 |
| 2026-11-11 | ANUNCIO INFORMACION PUBLICA REF 230562586-2026-01 | Anuncios | 983/2026 |
| 2023-07-17 | 1 CONSTITUCION GRUPOS POLÍTICOS (MANDATO 2023-2027) | Órganos de gobierno | PLN/2023/8 |

The non-urbanism employment notice is retained. The capture does not filter by
subject, category, or date. The source board rows provide no end dates or
separate attachment URLs; the public preview-document URLs are retained as the
document links. No dates are inferred.

## Planning and other datasets

The municipal site has a static PGOU/urbanism information page and a separate
official consultation publication for the proposed solar photovoltaic Plan
Especial:
[Consulta pública previa del Avance](https://www.lopera.es/plan-especial-para-la-ordenacion-de-actuaciones-vinculadas-a-la-generacion-de-energia-solar-fotovoltaica-en-el-termino-municipal-de-lopera/).
That publication provides an individual planning document and should be
considered useful planning material, but the verified pages do not expose a
maintained, comprehensive planning-project register/feed. The public notice
itself remains covered by the all-category e-board capture when posted there.
Accordingly `proyectos.enabled=false` is retained; this means the project
dataset does not claim complete planning coverage. `licencias.enabled=false`
because no reliable public granted-licence register was verified.
`schedule.enabled=false` and `geocode.jitter_missing=false` remain set.

## Validation and pagination safeguards

Using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:

- `python -m unittest municipio.test_lopera`: 5 tests passed.
- Tests retain a non-urbanism employment notice, traverse and deduplicate a
  synthetic multi-page response, mark a missing terminal-pager confirmation as
  truncated, retain already read rows while marking a failed later page as
  truncated, and ensure a failed initial fetch cannot look like a complete
  empty board.
- The Lopera adapter delegates cookie/session and Wicket pagination to the
  shared Gestiona reader. It treats an AJAX response without a next pager or an
  explicit Wicket hidden-pager confirmation as incomplete. A later fetch
  failure already leaves the shared reader's pending pager set, so recovered
  rows are returned as truncated. An initial-page exception is represented as
  an empty truncated result so the runner cannot write it as a complete empty
  board.
- The live read had no additional page to traverse and yielded five notices;
  the independent GET corroborated the real records. The tests exercise
  pagination behavior that the live board did not expose.
