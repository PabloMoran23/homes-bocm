# Villarcayo de Merindad de Castilla la Vieja — INE 09903

Verified live capture on 2026-12-07. Official sources were read anonymously and
read-only. Notice captures are returned pending classification; source categories
and procedures are retained unchanged.

## Municipal notices

- General electronic notice board:
  https://villarcayomcv.sedelectronica.es/board/
- Dedicated official employment board linked from the municipal website:
  https://villarcayomcv.sedelectronica.es/board/9753e838-f59b-11de-b600-00237da12c6a/
- Municipal urbanism page, which also links the current planning archive and
  names the 2015 municipal planning rules:
  https://villarcayo.burgos.es/urbanismo
- Municipal electronic seat homepage and notice-board link:
  https://villarcayomcv.sedelectronica.es/info.0

The home page is indexed publicly and links both notice boards. A direct HTTP
client received a redirect loop at `/info.0`; this did not block capture because
the official board URLs themselves responded and were read successfully.

The shared Gestiona reader successfully read the general board across its initial
page and four “Mostrar más” requests (five pages total). It found 40 unique public
notices and reported no truncation. The employment board exposed seven notices,
all already present in the general list; its additional list was read and unioned
by Gestiona document ID. The union therefore remains 40, with no duplicate rows.
The capture retained 40/40 published dates, titles, document preview URLs,
expedientes, descriptions, original categories and procedures. Publication dates
range from 2015-11-11 to 2026-12-04; the source supplied no end dates. The source
category counts were: Anuncios 16, Ayudas y Subvenciones 4, Bandos 1, Empleo
Público 7, Ordenanzas y reglamentos 8, Presupuesto 2, and Órganos de gobierno 2.
All topics were retained, including employment, notices, public aid, ordinances,
budgets and governing-body publications. The preview URLs are the attachment
entry points presented by Gestiona; no separate attachment links appear in the
board rows.

The separate employee list is a dedicated municipal board, so it is included even
though its current seven records duplicate the general board. The municipal
contractor profile is a separate procurement service and is not included in this
municipal notice capture. A general provincial gazette is also outside this
capture; the planning archive below is included as the dedicated municipal feed.

## Planning register

- Municipal urbanism index:
  https://villarcayo.burgos.es/urbanismo
- Dedicated Villarcayo query in the official Junta de Castilla y León planning
  archive:
  https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=09&municipio=903
- Current municipal Normas Urbanísticas Municipales in the BOCYL:
  https://bocyl.jcyl.es/boletines/2015/02/11/pdf/BOCYL-D-11022015-10.pdf
- Official archive document entry for those rules:
  https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId=291575

The archive query explicitly selects province 09 and municipality 903, matching
INE 09903. Its result announced 42 entries. All 42 were captured over three
pages (offsets 0, 15 and 30). Records retain the original instrument code, title,
publication date when present, agreement date, and register source identifier when
the source supplies one. Publication dates are present for 39 entries and range
from 1991-09-30 to 2020-11-30; agreement dates are present for 42 entries and
range from 1983-04-07 to 2020-10-29. Three oldest listing rows have no publication
date or bulletin link; they remain included with missing publication date and a
stable ID derived from their published row fields. No coordinates or geometry are
provided, so the project records are not marked publication-ready.

The municipal planning page directly links the register and the 2015 NUM. This is
a verified official planning feed and is retained as normal project output. The
general BOCYL is not ingested as an additional municipal notice source.

## Capture artifacts and validation

The requested local capture ran through `municipio.anuncios_runner.update` with
`manifest._output_dir` set to the job `evidence/` directory. It wrote:

- `evidence/anuncios.jsonl`: 40 records, all `clase: pendiente`.
- `evidence/anuncios_state.json`: `complete: true`, `clicks: 4`, `rows: 40`.
- `evidence/proyectos.jsonl`: 42 official planning-register entries.

The deterministic adapter test module passed all four tests with the requested
interpreter:
`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villarcayo_de_merindad_de_castilla_la_vieja`.

Coverage limits: geometry is unavailable in the planning list; the three oldest
planning rows lack publication dates and bulletin links. The notice capture itself
was live, non-empty and complete.
