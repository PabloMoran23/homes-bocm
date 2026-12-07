# Villarta de San Juan: notice and planning sources

Research and live capture: 2026-12-06.

## Notice sources

1. **Official electronic notice board (Gestiona):**
   https://villartadesanjuan.sedelectronica.es/board/
   The municipal website's electronic-sede page links to this host. The adapter
   calls the shared `municipio.gestiona_board.read_board` reader, which uses the
   session-bound “Mostrar más” request. One initial page and one AJAX page were
   visited; 11 notices were returned, with `truncated=false`.
2. **Municipal website Tablón archive:**
   https://villartadesanjuan.es/tablon-anuncios
   This official category exposes ten pages using `?start=5`, `?start=10`, …,
   `?start=45`. All ten pages were visited; 49 entries were returned. Entries
   were not filtered by their subject, including news and event posts filed in
   the official Tablón category. Explicit publication dates were available for
   all 49 entries; article descriptions were present for 21, and file/image
   links for 30. No expediente, procedure, or original category is exposed in
   this archive.

The live union contains 60 rows (11 Gestiona + 49 website archive); the source
URLs are distinct and the union has globally unique stable IDs. The runner wrote
the rows to `evidence/anuncios.jsonl` and state to `evidence/anuncios_state.json`.
The state records 11 requests/clicks across the two sources, 60 rows, and
`complete: true`. There were 12 HTTP page fetches total: two for Gestiona
(initial page plus one AJAX page) and ten archive pages. The runner's combined
`clicks` counter is 11 (one AJAX click plus ten archive page visits). Publication
dates range from 2017-11-08 through 2026-12-02.
The Gestiona board supplied a title, publication date, expediente, category,
procedure, description, and public preview URL on all 11 records. It returned
categories `Anuncios` (5), `Empleo Público` (3), and `Urbanismo` (3). A normal
non-urbanism notice (a padrón deregistration notice) is included.

Raw HTML evidence for the Gestiona first page and each of the ten archive pages
is retained under `evidence/municipal-archive-page-*.html` and
`evidence/gestiona-board-first-page.html`. Capture JSONL is the parsed evidence
for the additional Gestiona AJAX page.

The older municipal site, https://ayuntamientodevillartadesanjuan.es, points to
the same Gestiona sede and exposes the POM PDF used for planning below. No
separate notice archive was found there. The similarly named
https://villarta.sedelectronica.es/board/ was checked but excluded: its notices
refer to Villarta (Cuenca), so it is not this municipality. The Diputación's
municipal information page, https://www.dipucr.es/villarta-de-san-juan, has
general contact and municipal information but no dedicated notice board/archive.
The general BOP de Ciudad Real and the independent state procurement profile
were not ingested because they are separate feeds, not dedicated mirrors of
the municipal board. Useful references:
https://www.dipucr.es/ and https://contrataciondelestado.es/.

## Planning output

The official POM documentation is available at
https://ayuntamientodevillartadesanjuan.es/wp-content/uploads/2026/04/05_Normativa_Urbanistica.pdf.
It identifies the Plan de Ordenación Municipal and states definitive approval
on 2025-10-01. The adapter emits this plan as a project record with that explicit
approval date and no inferred publication date or geometry. The municipal
planning landing page is
https://villartadesanjuan.es/ayuntamiento/administraci%C3%B3n-y-gesti%C3%B3n/normativa/ordenanzas-urban%C3%ADsticas.
The older
https://ayuntamientodevillartadesanjuan.es/nnss/ page exposes the historic
Normas Subsidiarias, which are superseded in the current planning output by the
verified POM. No georeferenced geometry feed was verified.

Licences remain disabled because no public comprehensive granted-licence
register was identified. Schedule capture remains disabled. Missing-coordinate
jitter remains disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villarta_de_san_juan`
passes 3 tests, including non-urbanism notice parsing, Gestiona pagination, and
union of two archive pages. A live `municipio.anuncios_runner.update` with
`manifest._output_dir` set to `evidence/` returned `status=ok`, 60 rows, and no
truncation.
