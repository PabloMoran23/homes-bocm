# Horta de Sant Joan — INE 43071

Live source review and capture: 2026-12-06.

## Municipal notices

- Official eAdministració home: <https://hortadesantjoan.eadministracio.cat/> (HTTP 200).
- Official notice board: <https://hortadesantjoan.eadministracio.cat/board/> (HTTP 200).
  The page is an esPublico Gestiona board with a complete tabular listing of
  notices, including source title, file, procedure, category, description and
  publication date. All three rows in the live listing link to stable
  `/preview-document/<UUID>` URLs. The board contains no “Més publicacions”
  control or next-page link; it has a text search form but no separate public
  archive was exposed. The shared Gestiona reader returned all 3 rows, 0 paging
  clicks, `truncated: false`.
- Official transparency mirror/navigation page:
  <https://seu-e.cat/ca/web/hortadesantjoan/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis>
  (HTTP 200). It identifies the same eAdministració notice board as the place
  to access notices; it contains no separate list or archive, so it is not read
  as a second source.
- Pages visited for the live capture: the official home and `/board/`, the
  transparency mirror above, and all three `/preview-document/<UUID>` pages
  linked from the rows. The home request resolves to `/info.0` and advertises
  “Més publicacions”, which leads to the same `/board` list.
- The board links the separate [Catalan public procurement profile](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&keyword=horta+de+sant+joan&idCap=30229020&ambit=).
  The [general BOPT portal](https://aplicacions.dipta.cat/bopt/) is also a
  useful publication source. Neither is a dedicated municipal-board archive;
  they were not added to this municipal capture.

## Captured rows

`evidence/anuncios.jsonl` and `evidence/anuncios_state.json` are the live output
from `municipio.anuncios_runner.update` with `manifest._output_dir` set to this
directory. The rows retain original source category and procedure and remain
`clase: pendiente` for shared-pipeline classification.

| Source date | Title | File | Procedure | Category |
| --- | --- | --- | --- | --- |
| 2026-10-29 | Anunci d'informació pública del projecte | 542/2026 | Llicències Urbanístiques | Anuncis |
| 2026-06-09 | Anunci d'establiment règim dedicacions i retribucions càrrecs electes | 497/2023 | Corporació i Càrrecs Públics | Anuncis |
| 2025-06-04 | Exp 25-24 LLISTAT Aj. Horta de St. Joan | 457/2024 | Procediment Genèric | Anuncis |

Each row has a document preview URL. Its public preview page embeds a PDF, but
the PDF path is generated with a long access token; the stable preview-document
URL is retained as the official document link. The board exposes no separate
end date or attachment field in its rows. No publication dates were inferred.

The home and notice-board pages were also snapshotted under `evidence/` as
public source evidence. No login, write action or access-control bypass was
used. Coverage is complete for the current publicly listed board page; there
is no verified route to older withdrawn/expired notices in a public archive.

## Planning, licences and other feeds

The official transparency section lists “Projectes d'obres municipals” at
<https://seu-e.cat/ca/web/hortadesantjoan/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/projectes-d-obres-municipals-198>.
The page returns its shell and explanatory metadata (“Actualització:
28/05/2024 | Font: Propio ente”) but no project rows. The “Planejament
urbanístic” category is likewise only a section heading without a current
project inventory. The official municipality site
<https://hortadesantjoan.cat/> did not expose a reliable named planning-feed
archive in the reviewed pages. Therefore `proyectos.enabled: false`; no
projects, dates, or coordinates are synthesized. No public register of granted
licences was verified, so `licencias.enabled: false`. `schedule.enabled` and
`geocode.jitter_missing` are also false.

## Validation and limitations

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_horta_de_sant_joan`
  — 2 tests passed. They cover a non-urbanism notice and a two-page response
  through the shared reader, with ISO dates and stable source IDs.
- Live `anuncios_runner.update`: `status=ok`, 3 rows, 0 clicks,
  `truncated=false`, all 3 pending classification.
- Public-list coverage excludes withdrawn/expired items no longer presented on
  the current board and any unrelated provincial BOPT or independent
  procurement listings. No municipal dedicated issue archive was found.
