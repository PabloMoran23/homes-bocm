# Poblete municipal adapter research

## Official sources checked

- Municipal notice board: <https://poblete.es/tablon-anuncios>
- Board page 2, linked by its own pagination control: <https://poblete.es/tablon-anuncios/2>
- Homepage board preview: <https://poblete.es/>
- Electronic administration page, which links to the board: <https://poblete.es/sede-electronica>
- Urban-planning documents page: <https://poblete.es/ordenanzas-normas-urbanisticas>
- Contractor profile, a separate procurement service: <https://poblete.es/perfil-contratante>

The municipal homepage and electronic administration page both point to the same
municipal board. Its public list has numbered pages. Page 1 links to page 2; page
2 exposes a disabled “next” control, so the reader treats it as the end of the
available list. No separate board archive or dedicated Poblete issue archive was
linked from these pages. The board and its detail pages are hosted by the
municipality, so there is no separate provincial mirror to union into the
capture. The general BOP de Ciudad Real and the separate contractor profile are
not municipal board feeds and are outside this capture.

The municipal transparency link points to
<https://ayuntamientodepoblete.transparencialocal.gob.es/>. The endpoint failed
public retrieval in this run (expired TLS certificate, followed by a remote
disconnect on a retry). The accessible municipal website independently exposes
the board above; no evidence showed that the transparency portal is another
notice board, so it was not treated as an alternate board or as a board gap.

The official Normas urbanísticas page contains adopted planning instruments and
regulations, including a final approval notice for the Sector R-11 partial plan
modification. It is a documents collection, without an active project register
or project lifecycle data. It is therefore not configured as a reliable
planning-project feed; `proyectos.enabled` is false. Its public planning
announcements remain in the all-subject notice capture. No public licence
register was verified. Schedule capture is disabled.

## Capture method and coverage

`municipio.adapters.poblete:PobleteAyuntamientoAdapter` reads every numbered
board page and fetches each linked detail page. It does not filter by subject,
date, or category. IDs use the stable municipal board record number. Dates are
normalized only from dates explicitly printed by the listing or detail page.
Attachment links and descriptive text are retained when exposed. The source
currently does not expose a distinct category, procedure, or expediente field
for these entries.

Live capture was run with `municipio.anuncios_runner.update` and
`manifest._output_dir` set to the requested `evidence/` directory. Result:

- Board listing pages visited: 2 (`/tablon-anuncios` and `/tablon-anuncios/2`)
- Notice detail pages visited: 16
- Notices captured: 16, all marked `pendiente` by the shared pipeline
- Notices with an explicit publication date: 16; observed range 2026-03-23 to
  2026-12-01
- Notices with one or more attachment links: 15; one notice has no exposed
  attachment
- Pagination reported complete: yes (`truncated: false`)
- Parser/network page failures: none

The source HTML used for the live review is preserved in
`evidence/source_pages/` (two listing pages and sixteen detail pages); the
runner output is preserved in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. Completeness applies to the publicly exposed
board pages on the capture date; the site did not offer a separate historic
archive link.
