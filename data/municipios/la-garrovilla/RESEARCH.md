# La Garrovilla — INE 06058

## Official announcement sources

Live read-only capture verified 2026-12-06. The adapter returns the deduplicated
union of the official municipal electronic board and the municipality's own
paginated **Anuncios** archive:

- [Electronic notice board](https://lagarrovilla.sedelectronica.es/board/) — HTTP 200.
  The shared Gestiona reader followed its Wicket “Mostrar más” requests and
  returned 35 notices after 3 AJAX page requests. The board listed notices dated
  2023-07-10 through 2026-12-03. Each had a title, publication date, original
  board category, description, and official preview-document URL; the board did
  not expose separate attachment links in its list rows.
- [Municipal Anuncios archive](https://ayto-lagarrovilla.es/category/anuncios/) —
  HTTP 200. Followed all 5 linked pages (10, 10, 10, 10, and 5 notices; page 2
  through page 5 use the site's `/category/anuncios/page/N/` URLs). It returned 45
  notices dated 2022-04-05 through 2025-09-05. All had title, date, and original
  category; article text was retained where present. The cards exposed 78
  attachment links in total.

The live union contained 80 distinct notices, all with documented dates and
categories. All were emitted as `pendiente` for subsequent classification.
`anuncios_state.json` reports `complete: true`; no page errors, loops, or caps
were encountered. Capture output is in the job evidence directory as
`anuncios.jsonl` and `anuncios_state.json`.

## Other sources and scope

- The [municipal website](https://ayto-lagarrovilla.es/category/anuncios/) is an
  official archive, so it is read alongside the Gestiona board. Its category
  includes urbanism publications as well as other subjects; no category or date
  filtering is applied.
- [La Garrovilla Informa on Bandomovil](https://www.bandomovil.com/lagarrovilla)
  is a useful municipal communications feed. It is not presented as a dedicated
  notice-board or gazette archive and its exposed page is a recent-message feed,
  so it is not treated as an authoritative complete publication archive.
- The [BOP de Badajoz](https://www.dip-badajoz.es/bop/) is the general provincial
  gazette, not a dedicated La Garrovilla board or issue archive. It is outside
  this municipal capture. Independent employment and procurement services are
  likewise not municipal board mirrors.

## Planning, licences, and schedule

The municipal archive includes urbanism notices and the Gestiona board currently
lists planning documents, including a Plan General Municipal information set.
No separate, reliable feed of planning projects with structured project records
or verified geometry was found; therefore `proyectos.enabled` remains false.
Those urbanism publications are still captured without filtering in `anuncios`.
No public register of granted licences was verified. Licences and schedule are
disabled, and missing geocodes are not jittered.

## Validation

- `python -m unittest municipio.test_la_garrovilla`: 2 tests passed with the
  required local venv. Tests cover a non-urbanism employment notice, preserved
  source category/date/attachment data, and parsing notices over multiple archive
  pages.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` pointed at
  the job `evidence/` directory: `status=ok`, 80 rows, `truncated=false`.
