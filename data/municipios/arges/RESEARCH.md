# Argés — research and source coverage

## Official notices

- Primary source: [Municipal electronic notice board](https://arges.sedelectronica.es/board/), hosted by the municipality's official Gestiona electronic seat. Captured through the shared `municipio.gestiona_board` reader with `anuncios.enabled: true` and the explicit official `anuncios.board_url` in the manifest.
- Municipal mirror/reference page: [Bandos y Edictos — Tablón Anuncios Sede Electrónica](https://arges.es/ayuntamiento/bandos-y-edictos-tablon-anuncios-sede-electronica/). It links to the electronic seat and does not expose a distinct second list or archive.
- The board is an active-notice list with a Wicket “Mostrar más” pager, not an archive. The live capture retrieved both the initial page and one AJAX page. No public archive link or further list was exposed on the board or the municipal mirror during this review.
- Capture includes all entries returned by the board, without filtering. The board's own category/procedure values are retained by the shared reader. The general BOP de Toledo and procurement platforms are separate feeds and are outside this municipal-board capture; notices mirrored into Argés's seat remain included.

## Planning coverage

- Municipal reference: [Urbanismo](https://arges.es/areas-y-servicios/urbanismo/) publishes the Normas Subsidiarias (NNSS) and sector-specific urbanistic regulations as static documents. These are useful planning links, but this page did not expose a current inventory/feed of active planning proceedings.
- The municipal [plenary minutes of 30 April 2025](https://arges.es/wp-content/uploads/2025/07/18.-ACTA-PLENO-ORDINARIO-30-04-2025.pdf) mention initiation of an NNSS modification and suspension of certain tourist-accommodation uses. The minutes are not a maintained planning feed. Related notices on the municipal board are captured as announcements.
- Accordingly `proyectos.enabled: false`: no reliable live planning feed was verified for normal project output. Licences and schedule are disabled; no coordinates are inferred.

## Live capture evidence

- Official board URL fetched successfully with HTTP 200 on 2026-12-07.
- Pages visited in the live capture: 2 board-list pages (initial HTML plus one “Mostrar más” Wicket AJAX request) and 17 notice preview pages used to discover their file links. Both list requests and all 17 preview requests succeeded. The shared reader reported `clicks=1`; the runner state has `complete=true`.
- Captured: 17 unique notices. All 17 rows include title, expediente, procedure, original category, description, publication date and an official preview-document URL. The adapter reuses the shared Gestiona reader and also retrieved the PDF copy link exposed on each preview page (17 attachment links total). No end dates were supplied by these board rows.
- Available date range in this capture: 2022-07-01 through 2026-12-04. Original categories include employment and general announcements, among others; no subject filter was applied.
- The official municipal mirror page was also fetched (HTTP 200) and confirmed to link to the same seat. No extra municipal feed/archive was exposed there.
- Category counts: 11 `Anuncios`, 6 `Empleo Público`. All 17 notices are marked `pendiente` for subsequent shared-pipeline classification.
- Preserved evidence is in the requested `evidence/` output directory: the two board responses (`arges-board-page-1.html`, `arges-board-page-2.xml`), plus the runner capture (`anuncios.jsonl`, `anuncios_state.json`). The attachment links point to the official PDF previews.
