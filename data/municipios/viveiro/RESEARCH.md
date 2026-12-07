# Viveiro — INE 27066

## Official announcement sources

- Municipal site: https://viveiro.gal/. The municipal navigation explicitly labels
  **Taboleiro de anuncios** as official notices and links to the electronic seat.
- Official dedicated board: https://viveiro.sedelectronica.es/board/. Anonymous
  HTTP access returned the Gestiona `AdvertisementBoardListPanel`; the board shows
  a public “Mostrar máis” Wicket control. Captured the whole exposed listing with
  the shared Gestiona reader. The public home page and board are evidence that this
  is the municipal board, rather than a general provincial feed.
- The board returned 32 notices across the initial page and 3 “Mostrar máis”
  requests. The reader reported `truncated: false`; all 32 records have stable
  source document IDs, absolute preview-document URLs, titles, descriptions,
  expediente values and the original category and procedure. All 32 have an
  explicitly displayed publication date (range **2024-12-20–2026-12-05**); no
  closing dates were displayed. Categories present: Emprego Público (20), Anuncios
  (10), Órganos de goberno (1), Bandos (1). For example, non-urbanism employment
  notices and budget announcements are included without filtering.
- Public archive: no archive control or separate historical archive was exposed
  from the board page; Gestiona presents the active public board. This capture
  therefore covers all records exposed by the live board, not records no longer
  published there. The board did not expose a distinct attachment URL in row data;
  the official preview-document link is retained for each notice.

## Related official links

- Municipal employment information: https://viveiro.gal/recursos-humanos/.
- Municipal contracting profile: https://contrataciondelestado.es/ (the municipal
  site links it as a separate procurement service; it is not part of this board
  capture).
- Municipal ordinances and the PXOM transparency page are linked from the official
  site. They are separate subject pages, not additional notice-board mirrors.
- The provincial BOP is a separate general gazette. Notices on the municipal board
  which refer to the BOP are captured as board notices; the general BOP is not
  crawled as a municipal mirror.

## Other municipal feeds and limits

The municipal urbanism page, https://viveiro.gal/servizos/urbanismo/, describes
departmental functions and links to the PXOM record in the seat's transparency
portal. It provides forms and administrative information, but no current project
inventory, project register, or planning publication feed that can reliably be
captured as a normal project dataset. For that reason `proyectos.enabled` is false;
this is not a claim that Viveiro has no planning instruments. Application forms
are not treated as licences. `licencias.enabled`, `schedule.enabled` and
`geocode.jitter_missing` are false.

## Implementation and validation

- `portal.adapter` points to `municipio.adapters.viveiro:ViveiroAyuntamientoAdapter`;
  `anuncios.enabled: true` and the official `anuncios.board_url` are configured.
  The adapter delegates to the shared Gestiona reader and applies no subject,
  category or date filters.
- Live command path: `municipio.anuncios_runner.update(manifest)` with
  `manifest._output_dir = evidence/`. Result: 32 rows, 3 pagination requests,
  complete true. Preserved local source-page evidence in `evidence/board.html` and
  the resulting `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- `python -m unittest municipio.test_viveiro`: 2 tests passed, including a
  non-urbanism employment notice and a mocked two-page board traversal.
