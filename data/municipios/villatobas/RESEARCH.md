# Villatobas: source research

Verified 2026-12-06 using public, read-only HTTP requests.

## Municipal notices

- Official electronic office: <https://villatobas.sedelectronica.es/>
- Official notice board: <https://villatobas.sedelectronica.es/board/>
- The board is an `espublico` Gestiona board. Its public list exposes Documento,
  Expediente, Procedimiento, Categoría, Descripción, and Fecha de Publicación,
  together with document preview links. The shared `municipio.gestiona_board`
  reader follows the session-bound “Mostrar más” Wicket requests and captures
  every category without keyword or date filtering.
- The site presents a single public board list with older archive records in the
  same list; the live traversal reached the end of the pager. The board yielded
  61 distinct notices over the initial `/board/` page and six session-bound
  “Mostrar más” responses, with no reported truncation. The live files
  `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` record the capture.
  All 61 rows have a title, preview URL, publication date, case number, original
  category, description and procedure. No row exposed a separate end date.
  Publication dates range from 2014-07-15 to 2026-10-26. Captured categories:
  56 “Órganos de gobierno”, 4 “Presupuesto” and 1 “Bandos”. The bandos record
  concerns municipal labor days; the archive includes older council meeting
  minutes. IDs are unique in this capture and include the stable Gestiona
  document identity.
- The municipal website <https://villatobas.es/> returned HTTP 403 to the public
  read-only request used for this review. No other dedicated official municipal
  board mirror was found. The general Toledo provincial gazette is not included:
  it is a separate provincial publication, not a dedicated Villatobas board.
  Useful reference: <https://bop.diputoledo.es/>.

## Planning and other feeds

- Castilla-La Mancha's official urban-planning portal describes a regional
  system for municipal planning information and links the Planeamiento Municipal
  viewer: <https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal>.
  The viewer is an informational plan/document inventory, rather than a reliable
  continuously published feed of municipal project records. No feed suitable
  for project capture was verified, so `proyectos.enabled` is false.
- The regional portal has a separate agreements page,
  <https://urbanismo.castillalamancha.es/acuerdos-expedientes>, and a commission
  information page, <https://urbanismo.castillalamancha.es/expedientes-comisiones>.
  These pages did not expose a complete, filterable Villatobas project feed in
  the checks performed. The official regional planning viewer remains useful
  for reference; its documents are not substituted for municipal projects.
- No reliable public register of granted municipal licences was verified.
  `licencias.enabled` is false. No municipal schedule feed was verified;
  `schedule.enabled` is false. Missing coordinates are not jittered.

## Coverage

Capture coverage is the complete public Gestiona board traversal as returned by
the live reader (7 logical pages: `/board/` plus six Wicket “Mostrar más”
responses). The municipal website's 403 prevented checking its own pages
for mirrors or separate archive links; no such mirror was identified in the
official electronic office. The general provincial gazette and independent
procurement service are outside this municipal-board capture.
