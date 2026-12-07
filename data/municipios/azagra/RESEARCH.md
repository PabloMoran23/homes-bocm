# Azagra — INE 31042

Verified against public sources on 2026-12-07. The notice capture uses the
Gestiona reader shared by the pipeline. The separate planning snapshot comes
from the official Government of Navarra SIUN service.

## Public notices

- Official electronic seat and notice board: <https://azagra.sedelectronica.es/board/>.
  The board responds with HTTP 200 and exposes one active listing page. The
  shared reader found 7 notices, followed 0 “Más publicaciones” links, and
  returned `truncated: false`. All 7 have stable Gestiona document IDs and
  preview-document URLs. The exposed records include title, publication date,
  expediente, procedure, category and description (all 7/7 records have each
  of these fields). Publication dates run from 2026-11-11 through 2026-11-27;
  all 7/7 records have explicit dates, emitted as ISO `YYYY-MM-DD`. Original
  category counts: Anuncios 5, Urbanismo 1, Ordenanzas y reglamentos 1.
- All records remain pending classification. The capture includes non-urbanism
  records such as public-information edicts and the 2027 work calendar, along
  with urbanism, fiscal rules and other announcements. No category or date
  filters were applied.
- The board exposes a search field and category selector, but no archive or
  history link was present in the fetched board page. The home route currently
  redirects in a loop to anonymous HTTP clients, so the canonical direct board
  URL is configured and captured. This is a complete read of the currently
  exposed active board, not a historical backfill.
- The municipal site has a WordPress “Boletines” archive at
  <https://www.azagra.es/category/boletines/>. It lists monthly informational
  newsletters alongside general news posts, not an official notice-board or
  gazette archive; it is useful for municipal information but is not merged as
  notices. The municipal homepage links to the electronic seat and the SIUN plan
  portal. The general Boletín Oficial de Navarra and Navarra’s separate public
  procurement service are not dedicated Azagra board mirrors and are outside
  this capture.

## Planning output

- Municipal homepage: <https://www.azagra.es/> links to SIUN’s “Planeamiento
  Urbanístico Municipal” list. The public SIUN index is
  <https://administracionelectronica.navarra.es/SIUN_Consulta/api/Instrumentos/PG/municipio/false>.
- The list has one current Azagra plan, SIUN instrument `16973`, “HOMOLOGACIÓN
  PLAN MUNICIPAL”, marked current and effective. Its detail record is
  <https://administracionelectronica.navarra.es/SIUN_Consulta/api/Instrumentos/16973>.
  SIUN documents definitive approval on 2010-03-05 and exposes eight PDF
  documents plus map-viewer links. The adapter emits this single verified
  current-plan record separately from notices.
- The map links open a GIS viewer; no directly downloadable vector geometry was
  verified. Coordinates and geometry are null and `publication_ready` is false.
  The record keeps the official SIUN detail URL and the plan documents. No
  licence register was verified, so licenses are disabled. Scheduled runs are
  disabled; missing-coordinate jitter is false.

## Validation and evidence

- `python -m unittest municipio.test_azagra`: 3 tests passed, including a
  non-urbanism notice, multi-page Gestiona traversal and SIUN current-plan
  validation.
- Live `municipio.anuncios_runner.update` on 2026-12-07: `status: ok`, 7 rows,
  0 clicks, `truncated: false`; all 7 are marked `pendiente` by the shared
  pipeline.
- Live project extraction: `status: ok`, 1 current plan, no verified geometry.
- Source and output evidence is saved in `evidence/`: board HTML, notice JSONL
  and state, SIUN index and detail JSON, and the separate project JSONL.
