# Vilaflor de Chasna: source research

Capture reviewed 2026-12-06 using public, read-only HTTP access.

## Official notices

- The municipal website's **Tablón de Anuncios** links both point to the official electronic seat board: [https://vilaflordechasna.sedelectronica.es/board/](https://vilaflordechasna.sedelectronica.es/board/). The municipal home is [https://vilaflordechasna.es/](https://vilaflordechasna.es/) and identifies the electronic seat and notice board as municipal services.
- The site uses Gestiona (`vilaflordechasna.sedelectronica.es`). The manifest enables announcements and fixes this official board URL; `anuncios_runner.update` uses the shared Gestiona reader. The shared reader parses all displayed rows, retaining the original title, expediente, procedure, category, description, publication date, and document preview URL. Its stable IDs include the Gestiona host and document UUID.
- The board returned HTTP 200 and exposed one listing page, with 8 distinct current notices, 0 “Mostrar más” clicks, no cap or failed page, and `truncated=false` / `complete=true`. The public page contained no archive, historical, expired-notice, or date-filter control, so no additional archive page was exposed to capture. The municipal home has the same board link, not a second list.
- Live metadata: all 8 rows have an explicit publication date, expediente, procedure, category, description, and preview-document URL. No row provided an explicit end date. Publication dates range from 2026-11-10 through 2026-12-02. Original categories include Ayudas y Subvenciones, Bandos, Presupuesto, Ordenanzas y reglamentos, and Anuncios; procedures include Concesión de Subvenciones, Contrataciones, Elaboración y Aprobación del Presupuesto, Disposiciones Normativas, and Procedimiento Genérico. Capture includes an education subsidy notice, two bandos, a budget notice, three ordinances, and a notarial edict; none was filtered by topic.
- Captured row dates and source metadata:

| Publication date | Title | File / expediente | Original procedure | Original category |
| --- | --- | --- | --- | --- |
| 2026-12-02 | Anuncio Resolución Provisional | 628/2026 | Concesión de Subvenciones | Ayudas y Subvenciones |
| 2026-12-01 | BANDO MERCADO DE INVIERNO 2026 | 169/2026 | Contrataciones | Bandos |
| 2026-12-01 | FIESTAS EN HONOR A LA INMACULADA CONCEPCIÓN 2026 EN JAMA | 169/2026 | Contrataciones | Bandos |
| 2026-11-25 | PRESUPUESTO | 1145/2026 | Elaboración y Aprobación del Presupuesto | Presupuesto |
| 2026-11-24 | EXP 943-2026 | 943/2026 | Disposiciones Normativas | Ordenanzas y reglamentos |
| 2026-11-24 | EXP. 872.2026 | 872/2026 | Disposiciones Normativas | Ordenanzas y reglamentos |
| 2026-11-24 | EXP. 949.2026 | 949/2026 | Disposiciones Normativas | Ordenanzas y reglamentos |
| 2026-11-10 | EDICTO 25.26.L | 31/2026 | Procedimiento Genérico | Anuncios |

`evidence/source-board.html` preserves the listing response. `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the live local capture and state.

## Other official publications and adjacent sources

- The official municipal website's “Tablón de anuncios, bandos y edictos” is the same Gestiona board above, linked from its [home page](https://vilaflordechasna.es/).
- The [Boletín Oficial de la Provincia de Santa Cruz de Tenerife](https://www.bopsantacruzdetenerife.es/) publishes general provincial issues, not a dedicated Vilaflor municipal board/archive. It is out of scope under the municipal-source boundary. Individual municipal notices can direct the reader to the seat board; that does not make the general BOP a second municipal feed.
- The seat links to the [Spanish Public Procurement Platform](https://contrataciondelestado.es/), a separate procurement service. No dedicated Vilaflor notice board/archive on that service was identified; it is not part of this capture. The board itself already includes notices in all its categories, including procurement-related classifications where present.

## Planning and other project coverage

- The municipal [Urbanismo page](https://vilaflordechasna.es/urbanismo) gives the department's responsibilities and has a municipal works news item, but does not expose a reliable, browsable record feed for planning files or projects. The municipality's [official seat](https://vilaflordechasna.sedelectronica.es/info.0) is currently the notice-board source, rather than a verified structured planning feed.
- Gesplan has a page about its commissioned “Fase 1 del Plan General de Ordenación de Vilaflor de Chasna” ([assignment page](https://www.gesplan.es/assignments/fase-1-del-plan-general-de-ordenacion-de-vilaflor-de-chasna/)). This is a contractor's project-detail page, not a municipal planning publication feed. Since no reliable municipal-authority feed of planning records was verified, `proyectos.enabled` is false and the normal project output is not represented as complete. No coordinates or dates have been inferred.
- `licencias.enabled` and `schedule.enabled` remain false. Missing geocodes are not jittered.

## Validation and coverage

- Required command: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vilaflor_de_chasna` — 3 tests passed. Tests cover a non-urbanism bando and multiple-page reader traversal/deduplication with deterministic fixtures.
- Live local capture: `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/` returned `status=ok`, 8 rows, 0 pagination clicks, and `truncated=false`. Every capture remains `clase=pendiente` for subsequent classification.
- Scope is the complete set of currently exposed notices on the municipal board. The source offers no archive controls, so this capture does not claim historical notices beyond what that official public board displays.
