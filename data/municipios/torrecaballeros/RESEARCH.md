# Torrecaballeros — research and capture

## Official sources reviewed

- **Electronic notice board (Gestiona):** https://torrecaballeros.sedelectronica.es/board/ . The live endpoint returned HTTP 200 and explicitly displayed “No se han encontrado elementos”; zero notice rows were present. The home page also displayed the same empty message: https://torrecaballeros.sedelectronica.es/info.0 . The shared `municipio.gestiona_board.read_board` reader checked the board and reported 0 clicks, 0 records, and `truncated=false`.
- **Municipal web archive:** https://torrecaballeros.net/blog/ . The official municipal site labels its homepage section “Últimas noticias y anuncios” and exposes an archive. Its public WordPress REST API at https://torrecaballeros.net/wp-json/wp/v2/posts provides the archive as 12 pages (100 records per page, last page partial). The adapter reads every page without date, category, subject, or keyword filters and unions these with the Gestiona results. The source archive includes announcements as well as general news; entries remain pending classification. The site showed archive navigation through page 279 in HTML, while the REST endpoint reported 1,116 posts in 12 API pages during this capture.
- **Related municipal pages:** Profile of the contracting authority: https://torrecaballeros.net/perfil-del-contratante/ ; municipal ordinances and planning documents: https://torrecaballeros.net/ordenanzas/ . These pages provide useful links/documents but are not an independent municipal notice-board feed. The separate provincial bulletin and procurement service are not included in this capture.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory. The adapter called the shared Gestiona reader and the municipal archive reader.

- Pages/requests visited: 1 Gestiona board page; 12 WordPress post archive pages; 1 category metadata request. No archive page failed or repeated.
- Retrieved: 0 Gestiona notices and 1,116 municipal archive records; 1,116 unique stable IDs in the combined output.
- Archive publication dates explicitly supplied by WordPress: 1,116 records, ranging from 2016-02-08 through 2026-12-01. Dates were normalized to `YYYY-MM-DD`; no missing dates were filled.
- Metadata in the combined JSONL: 1,116 titles, source URLs, dates and original archive categories; 1,115 descriptions/excerpts; 266 records with attachment links. The source API does not expose a distinct procedure field for these posts. Gestiona contributes no metadata because the current board is empty.
- Completion: `truncated=false`; runner state reports `complete=true`, 1,116 rows, and 12 archive pages/clicks. Local evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Parser coverage: tests include an employment notice (non-urbanism), category/date/expediente preservation, Gestiona pagination, archive pagination, and archive attachments.

## Planning, licences and schedules

The municipality publishes the Normas Urbanísticas Municipales and a modification among its static ordinances, and individual urban-planning announcements can appear in the general BOCYL/BOP. Research did not find an authoritative, current, structured municipal planning feed that enumerates active projects or proceedings. Those static materials and general gazette issues do not establish a reliable current project inventory. `proyectos.enabled` therefore remains false. No complete public licence register was verified, so `licencias.enabled` is false. `schedule.enabled` is false because no verified municipal execution schedule was found. Missing-coordinate jitter is disabled.
