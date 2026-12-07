# Riola — INE 46215

Verified live on 2026-12-06. Public read-only capture; no external writes.

## Notice sources and coverage

- [Official Gestiona notice board](https://riola.sedelectronica.es/board/) — HTTP 200.
  The shared `municipio.gestiona_board.read_board` reader visited its one
  rendered table page (0 “more” clicks). It returned **9 notices**, with
  `truncated: false`. All 9 include a stable Gestiona document ID, preview URL,
  title, publication date, expediente, original procedure, original category,
  and description. Dates range from **2026-01-22 to 2026-12-04**; no end date is
  displayed. Each preview-document link is the official source document link.
  The table contains 4 subsidy-status notices, 2 public-employment notices, a
  plenary-session notice, an ordinance consultation and a generic calendar
  notice; no category or subject filter is applied.
- [Sede home / public announcements](https://riola.sedelectronica.es/info.0) —
  HTTP 200. Its “Més publicacions” Wicket control was followed for 3 AJAX
  responses after the initial 3 entries (3 + 3 + 3, then an empty response with
  no further control). The 9 unique document URLs exactly match the board's 9
  notices. This public recent-items panel is a duplicate view, not a second
  archive. No separate historical-board archive was exposed.
- [Municipal selection-process list](https://ajuntamentderiola.es/processos-selectius/)
  — HTTP 200; one public listing/document record, dated 2019-10-08 on the
  municipal page. Its attached PDF is linked in the capture.
- [Municipal tender list](https://ajuntamentderiola.es/licitacions/) — HTTP
  200; one tender publication, dated 2018-10-23 on the municipal page. Its
  public notice and specifications PDFs are attached. The page also links to
  Riola's [State procurement profile](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&idBp=osgRYv%2FLkoWiEJrVRqloyA%3D%3D);
  that separate procurement service was not crawled. The municipal publication
  itself is included.

The municipal homepage links directly to the Gestiona board. The static
`Processos selectius` and `Licitacions` pages are the two additional dedicated
municipal publication lists found and captured. The municipal `Ordenançes`
page is a reference collection of standing rules, rather than an announcement
list; the active ordinance consultation is already in the board. The general
WordPress year/category news archives mix unrelated news and are not an
official notice-board archive. The general BOP de València is outside this
municipal capture; its notice copies that are posted to the municipal board
remain included. No BOP-wide or procurement-feed gap is counted against the
municipal board.

**Notice capture result:** 11 records, all newly captured as `pendiente` by the
shared pipeline. Nine are from Gestiona and two from the dedicated municipal
website lists. The board plus both municipal list pages were reachable; no
source failure, pagination cap or loop occurred. Source metadata date fields
are preserved only where present. The selection and tender page publication
timestamps are explicit CMS metadata, not inferred dates from PDF filenames.

## Planning source and output

The municipal [Urbanisme i medi ambient](https://ajuntamentderiola.es/urbanisme-i-medi-ambient/)
page links to the [planning and planning-regulations transparency page](https://ajuntamentderiola.es/planejament-urbanistic-i-normativa-urbanistica/).
That page links to the Riola-specific [GVA planning directory](https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46215%20RIOLA/).
The corresponding [sede transparency entry](https://riola.sedelectronica.es/transparency/c4e33a97-b207-4465-8c28-434ab32642d0)
identifies “Planejament General” and “Pla general (10)”. The read-only crawl
visited **8 directory pages**: the municipality index, plan type, named Plan
General folder, and five document subfolders. It found **10 PDF documents**
(approval agreement, BOP publication, directives, fiches, planning memorandum,
urbanistic rules, three planning sheets and a catalogue). The normal project
output contains one named Plan General record with all 10 official document
links. The source does not establish a publication date in the index, and none
is assigned. Geometry is unavailable from the directory; project output marks
`geometry_status: unavailable` and `publication_ready: false`.

No public granted-licence register was verified. `licencias.enabled` and
`schedule.enabled` remain false, and `geocode.jitter_missing` is false.

## Evidence and validation

- Local live capture: `evidence/anuncios.jsonl` (11 rows),
  `evidence/anuncios_state.json` (`complete: true`, 0 board clicks) and
  `evidence/proyectos.jsonl` (1 plan, 10 linked documents).
- `python -m unittest municipio.test_riola -v` using the requested batch venv:
  **4 tests passed**. Tests cover a non-urbanism subsidy notice, shared-reader
  pagination, both dedicated municipal list parsers and deduplicated planning
  directory traversal.
- Live notice capture was run through `municipio.anuncios_runner.update` with
  `manifest._output_dir` set to the supplied `evidence/` directory. Project
  output was captured directly with the Riola adapter. No database, deployment,
  GitHub, or external write was used.
