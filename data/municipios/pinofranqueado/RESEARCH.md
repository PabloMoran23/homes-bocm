# Pinofranqueado — INE 10146

Verified live on 2026-12-06. The public municipal notice board returned 20
records and both exposed pages were read. New board records remain pending
classification for the shared pipeline. No subject, category, or date filtering
was applied.

## Official sources and coverage

- [Sede Electrónica de Pinofranqueado](https://pinofranqueado.sedelectronica.es/)
  identifies the municipal “Tablón de anuncios” service.
- [Municipal Tablón de anuncios](https://pinofranqueado.sedelectronica.es/board/)
  — HTTP 200. This is the official public board and the configured anuncios
  source. The board initially shows “Todos”; its category menu exposes Anuncios,
  Ayudas y Subvenciones, Bandos, Empleo Público, Ordenanzas y reglamentos,
  Órganos de gobierno, Presupuesto, and Urbanismo. The unfiltered “Todos” list
  was used so all categories are unioned without category filters. The board
  uses a Wicket “Mostrar más” request for later rows.
- No separate municipal archive, archive URL, or historical board list was
  exposed by the board page or its navigation during this review. The board is
  the live public listing; no broader historical completeness is claimed.
- [SITEX Plan General Municipal record](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37425)
  — official Junta de Extremadura planning registry, HTTP 200; it explicitly
  names Pinofranqueado and marks its Plan General Municipal as vigente. Its
  record states approval 2020-09-24, publication 2022-08-23 in DOE, and deposit
  CC/043/2022. This verified current planning record is emitted separately in
  normal `proyectos` output. Geometry was not available in the parsed record.
- Useful separate publications: [BOP de Cáceres](https://bop.dip-caceres.es/)
  and [DOE](https://doe.juntaex.es/). These are general provincial/regional
  gazettes, not dedicated municipal board archives, so they are not merged into
  the municipal announcements feed. The [state procurement platform](https://contrataciondelestado.es/)
  is likewise a separate procurement service and is outside this municipal
  board capture.

## Live announcement capture

Executed `municipio.anuncios_runner.update` with `manifest._output_dir` set to
`evidence/`. It returned `status=ok`, `rows=20`, `clicks=1`, `truncated=false`;
`evidence/anuncios_state.json` records `complete=true`. The reader visited the
initial listing and one “Mostrar más” AJAX page. The board's category-menu
options were also inspected; they are filters, not separate feeds.

All 20 rows have an explicit publication date, expediente, original category,
procedure, description, and official document-preview URL. Publication dates
range from 2024-12-23 through 2026-11-26. No row exposed a publication end date.
The source values are 19 category “Ayudas y Subvenciones” and 1 “Anuncios”; 19
procedure “Procedimiento Genérico” and 1 “Concesión de Subvenciones”. There are
19 records under expediente `11/2022` and one under `33/2026`. Each preview URL
is retained as the official document link. The board returned all 20 rows with
no pagination loop or fetch failure.

The board currently lists only these 20 visible records; the source does not
provide a separate public historical archive in its UI. Thus `complete=true`
means the unfiltered exposed board listing was fully paged, not that removed or
expired historical notices are represented. The general gazettes and
procurement service above remain separate feeds by scope.

## Project and service settings

The SITEX PGM record is a verified planning feed, so `proyectos.enabled=true`.
Its geometry is not included in the accessible record parsed here; the project
output keeps `lat`, `lon`, and `geometry` null and `publication_ready=false`.
No reliable public granted-licence register was verified, so
`licencias.enabled=false`. `schedule.enabled=false` and
`geocode.jitter_missing=false`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pinofranqueado`
  — 5 tests passed, including a non-urbanism employment notice, two-page
  Gestiona AJAX pagination, and SITEX planning metadata checks.
- Live `anuncios_runner.update` — 20 notices, complete unfiltered board read.
- Live `PinofranqueadoAyuntamientoAdapter.backfill_proyectos` — one current PGM
  record from SITEX; no coordinates or geometry fabricated.
