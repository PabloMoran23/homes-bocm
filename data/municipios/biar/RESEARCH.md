# Biar: municipal notices and planning sources

## Official sources

- [Electronic notice board](https://biar.sedelectronica.es/board/) on the
  [official electronic office](https://biar.sedelectronica.es/). It is an
  esPublico Gestiona board. The adapter calls the shared `read_board` reader and
  preserves every row returned, including its original category, procedure,
  expediente, description and explicit publication date. No category or date
  filters are applied.
- [Municipal Ajuntament archive](https://www.biar.es/category/ajuntament/), the
  same official category reached through the [Ayuntamiento archive
  alias](https://www.biar.es/es/category/ayuntamiento/). The public archive
  exposes historical municipal publications and is read through its public
  WordPress API: [category discovery](https://www.biar.es/wp-json/wp/v2/categories?slug=ajuntament)
  and [the first paginated posts response](https://www.biar.es/wp-json/wp/v2/posts?categories=47&per_page=100&page=1), followed by pages 2 through 6.
  Every public post in this category is retained without subject filtering.
  This broad archive also contains general municipal communications and plenary
  notices; they remain because the source archive does not separate them from
  public announcements.
- The office [transparency portal](https://biar.sedelectronica.es/transparency)
  was checked; it did not expose a separate municipal notice archive. The
  general provincial gazette is a separate publication and is outside this
  municipal capture.

## Capture and coverage

Live read performed through `municipio.anuncios_runner.update` on 2026-12-07,
with `manifest._output_dir` set to `evidence/`:

- State: `status=ok`, `complete=true`, `truncated=false`.
- Final deduplicated output: **595 notices** in `evidence/anuncios.jsonl` — 7
  current board rows and 588 unique municipal archive posts. One identical URL
  appeared in both sources and was deduplicated.
- Pages/requests visited: one Gestiona board page (no additional “show more”
  pages were offered); one WordPress category lookup plus all six public post
  API result pages (`page=1..6`, 100 rows per page maximum, 589 posts returned).
  The runner reports five archive pagination steps in addition to the first
  result page. The archive's HTML navigation also exposes historical pages;
  the API total was 589 and all six result pages were read.
- The board's 7 records have explicit titles, categories, procedures,
  expedientes, descriptions and dates; all dates were normalized to ISO format.
  Categories present: Anuncios (4), Ordenanzas y reglamentos (2), and Empleo
  Público (1). Board publication dates range from 2025-02-14 through 2026-12-03.
- Of the 588 archive posts kept after deduplication, all 588 have a published
  date (2014-10-27 through 2026-11-26); 379 have a rendered description and 85
  include attachment links exposed in the post body. Titles and original post
  URLs are available for all. The WordPress category counter reports 592 while
  the public posts endpoint reports 589 and six pages; all 589 publicly
  returned posts were read. The category counter discrepancy is retained here
  as a source metadata difference, not a failed page.
- Gestiona exposes the current notice board, not a historical archive of
  notices after their exposure period. The municipal website archive supplies
  older publications where they were posted there; removed board-only notices
  cannot be reconstructed from the current board.

## Planning and other output

The municipal archive includes explicit public-planning posts, including
[public information on a landscape integration study](https://www.biar.es/informacion-publica-estudio-de-integracion-paisajistica-pol-8-parc-157/)
and [a PGOU modification notice](https://www.biar.es/informacion-publica-de-la-modificacion-puntual-no-17-del-plan-general-de-ordenacion-urbana-implantacion-energias-renovables-en-el-termino-municipal/).
The adapter writes these planning-specific records separately to the normal
projects output. The archive is mixed and does not provide a complete current
plan inventory, status history or verified project geometries, so project
records are marked `publication_ready: false` and carry no inferred coordinates.
The verified archive currently yields 14 planning-related records (published
2022-09-16 through 2026-09-29). No public register of granted licences was
verified. Schedule capture remains disabled.
