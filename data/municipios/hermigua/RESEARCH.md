# Hermigua: official notices and planning sources

## Official notice board

- Main official board: <https://hermigua.sedelectronica.es/board/>.
- The official sede home page (<https://hermigua.sedelectronica.es/info.0>) links to the same “Tablón de anuncios” and shows recent items. It does not expose a distinct second notice list.
- Platform: Gestiona (`hermigua.sedelectronica.es`). The manifest enables announcements and points to the official `/board/`; the shared `municipio.gestiona_board.read_board` reader handles pagination.
- Live read: **50 notices**, **5 “Mostrar más” AJAX clicks**, six response pages visited (initial page: 10 rows; pages 2–5: 10 rows each; final page: zero rows and no further “Mostrar más”). The reader returned `truncated=false`; `anuncios_state.json` says `complete=true`.
- Every row had an explicit publication date, source category, procedure, expediente, description and document UUID. The dates span **2024-05-03 to 2026-12-04**. All 50 source categories are “Anuncios”. Procedures: Selecciones de Personal y Provisiones de Puestos (26), Procedimiento Genérico (12), Elaboración y Aprobación del Presupuesto (4), Actividades o Cursos (2), Contrataciones (2), and one each for Calidad, Convocatoria de La Junta de Gobierno Local, Genérico por Concurrencia Competitiva, and Modificaciones Presupuestarias. Records include the durable public preview-document URL, which presents the official PDF attachment.
- The captured items include employment, budgets, courses, procurement-related notices and general notices. No subject filter is applied.
- The board exposes a “Todos” view and a “Mostrar más” control. No historical archive link or separate dated archive was exposed on the official board/home page during this read. Coverage is complete for the currently exposed board list; this does not assert an unexposed historical archive.
- Public-profile links lead to the independent State procurement platform. The general BOP de Santa Cruz de Tenerife is a provincial gazette, not a dedicated Hermigua board, so neither is merged into this capture. Both can be useful for searches outside this municipal-board feed.

## Planning inventory (separate project output)

- Verified source: GRAFCAN's BDP de Canarias municipal inventory, <https://geobdp.grafcan.es/core/municipios/38021/>. It is a dedicated Hermigua page and exposes two instrument records: the Plan General de Ordenación and the partial revision for the cemetery area.
- The live inventory generated two records with stable GRAFCAN IDs and direct public detail links. Published dates present in the source titles were preserved: PGO **2007-01-17** (BOC) and **2007-03-12** (BOP); cemetery revision **2015-10-21** (BOC). No geometry was inferred.
- The official Gobierno de Canarias planning archive also exposes a Hermigua page (<https://www3.gobiernodecanarias.org/aplicaciones/archivoplaneamientopt/pages/consulta/islaMunicipio.jsp?municipio=21&provincia=38>) showing “Planeamiento general (2)”. Its session-scoped category view returned a PGO record and a 1992 Delimitación de Suelo Urbano, but did not show the 2015 cemetery revision listed by GRAFCAN. The normal project output uses the dedicated GRAFCAN municipal inventory; the discrepancy is noted here as a cross-catalog coverage limitation.
- The official SITCAN open-data catalog identifies the Hermigua planning dataset and its PGO and cemetery-revision resources: <https://opendata.sitcan.es/dataset/planeamiento-urbanistico-de-hermigua>. The municipal transparency page for the Plan General is also useful for large original plan documents: <https://transparencia.villadehermigua.com/eu/ordenacion-del-territorio/plan-general>.

## Evidence and validation

The live capture was run with the specified local Python environment and `municipio.anuncios_runner.update`, with `manifest._output_dir` set to `evidence/`. It produced `evidence/anuncios.jsonl` (50 rows), `evidence/anuncios_state.json` (complete), six saved board response pages, `evidence/proyectos.jsonl` (2 rows), and `evidence/planning_inventory.html`. Tests are deterministic and local: `python -m unittest municipio.test_hermigua` passes (2 tests), covering a non-urbanism notice and multi-page board traversal.
