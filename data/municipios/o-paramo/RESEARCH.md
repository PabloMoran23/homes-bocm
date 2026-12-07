# O Páramo — INE 27043

## Official sources

- [Sede Electrónica de O Páramo](https://concellodeparamo.sedelectronica.gal/) is
  the primary municipal announcement board. A live read on 2026-12-06 redirected
  from `/` to `/info` and then failed in a redirect loop; `/info.0` also returned
  a 302 to itself. No login, session bypass, or other restricted access was used.
- [Municipal Edictos archive](http://www.concellodeparamo.es/portal_localweb/p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=357&language=gl&codResi=8&codMenuPN=372&codMenu=383&layout=p_156_contenedor1_ayto_paramo.jsp&level=1)
  returned HTTP 200 and no notice rows during the live read.
- [Oferta de Emprego Municipal archive](http://www.concellodeparamo.es/portal_localweb/p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=739&language=gl&codResi=8&codMenuPN=386&codMenu=388&layout=p_156_contenedor1_ayto_paramo.jsp&level=1)
  returned HTTP 200 and exposed a two-page archive. Its linked detail pages are
  municipal records and were read to preserve explicit dates and attachments.
- The [Ordenanzas archive](http://www.concellodeparamo.es/portal_localweb/p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=354&language=gl&codResi=8&codMenuPN=372&codMenuSN=379&codMenu=380&layout=p_156_contenedor1_ayto_paramo.jsp&level=1)
  returned five municipal rules (including fiscal ordinances and regulations).
  The linked [Regulamentos](http://www.concellodeparamo.es/portal_localweb/p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=358&language=gl&codResi=8&codMenuPN=372&codMenuSN=379&codMenu=381&layout=p_156_contenedor1_ayto_paramo.jsp&level=1)
  and [Taxas](http://www.concellodeparamo.es/portal_localweb/p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=355&language=gl&codResi=8&codMenuPN=372&codMenuSN=379&codMenu=382&layout=p_156_contenedor1_ayto_paramo.jsp&level=1)
  lists returned no rows.
- [SIOTUGA planning inventory](https://siotuga.xunta.gal/siotuga/urb) is the
  official Xunta de Galicia planning feed. Its row for INE 27043 identifies the
  Plan Básico Municipal and approval date 2023-02-13.
- The [BOP Lugo](https://deputacionlugo.gal/boletin-oficial-da-provincia) and the
  municipal [Perfil de Contratante](http://www.concellodeparamo.es/portal_localweb/p_156_contenedor1_ayto_paramo.jsp?seccion=s_fdes_PC_paramo.jsp&codbusqueda=314&language=gl&layout=p_156_contenedor1_ayto_paramo.jsp&codResi=8)
  are useful separate services. The general provincial gazette and separate
  procurement feed are outside this municipal-board capture.

## Live announcement capture (2026-12-06)

`municipio.anuncios_runner.update` was run with `manifest._output_dir` set to
`evidence/`. It returned `status=ok`, 20 rows, 25 clicks, and `truncated=true`;
`evidence/anuncios_state.json` records `complete=false`. The captured union is
from the accessible official municipal archive mirrors; the inaccessible seat
means it cannot be treated as a complete board snapshot.

The reader fetched 26 municipal archive pages: five list categories (with the
employment archive on two pages), plus all 20 linked notice detail pages. It
followed the archive's next-page link and retained every listed item without
topic, category, or date filtering. The capture has 15 entries from “Oferta de
Emprego Municipal” and five from “Ordenanzas”; the Edictos, Regulamentos, and
Taxas lists had no rows. The detail pages explicitly provide publication dates
for all 20 records (range 2016-10-20 through 2026-05-21), creation dates for all
20, and 44 attachment links in total. The pages did not expose a separate
expediente number, procedure, end date, or description field, so those remain
empty. Each record retains its detail URL, archive source URL, original section
label, and attachment URLs in
`evidence/anuncios.jsonl`; all are marked pending classification by the shared
runner.

The seat failure is a documented coverage gap, not an empty-board result. The
municipal rules sections are included as official municipal publications. The
BOP is a general provincial gazette, so it is not substituted for the municipal
board. The procurement profile is also a separate service.

## Planning and other output

The SIOTUGA live row produced one normal project record in
`evidence/proyectos.jsonl`: Plan Básico Municipal de O Páramo, with the explicit
approval date 2023-02-13. No verified project geometry was available, so
coordinates and geometry remain null and `publication_ready` is false. This is
the reason `proyectos.enabled` remains true. `licencias.enabled` and
`schedule.enabled` are false, and `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_o_paramo` — 3 tests passed.
- The tests cover a non-urbanism employment notice, stable document metadata and
  attachment extraction, pagination across two archive pages, propagation of
  the inaccessible seat as a truncation gap, and the explicit SIOTUGA plan date.
- The live notice capture returned 20 rows; the live SIOTUGA extraction returned
  one project record. The notice capture is intentionally incomplete because
  the primary electronic board returned a redirect loop.
