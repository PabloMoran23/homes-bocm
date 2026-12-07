# Gádor: municipal notices and urban planning research

## Official notice sources

The official municipal site identifies the Ayuntamiento de Gádor electronic notice board, with sections for Alcaldía, other administrations, private notices of interest, public information, service concessions, works/services/supplies procurement, public employment, disposals, rules, personnel, plans and programmes, plenary notices, presidency, and subsidies. The official home page links both the current board and its historical public archive.

- Municipal site and its notice board: <https://www.gador.es/Servicios/cmsdipro/index.nsf/index.xsp?p=SedeGador> and <https://www.gador.es/Servicios/cmsdipro/index.nsf/tablon_view.xsp?p=Gador>
- Diputación de Almería's dedicated mirror/listing, filtered to Ayuntamiento de Gádor: <https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/VporEntidadCategoria?OpenView&ExpandView&Count=5000&RestrictToCategory=Ayuntamiento+de+Gador&id=04047>
- Official historical-public-board entry point: <https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablonhp_view_perfil.xsp?p=SedeGador&tema=0>
- Dedicated historical view documented by the platform: <https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/VporEntidadCategoria?OpenView&Count=5000&RestrictToCategory=Ayuntamiento+de+Gador&id=04047>
- Diputación's own documentation describes the active and archived notice databases and their entity-wide views: <https://www.dipalme.org/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=5B4D5ACCE8847FA4C1256CEC002F04FB&p=dipalme>

The shared board URL intentionally uses the dedicated entity view, not the general BOP or an independent procurement service. The entity-wide Domino view is expanded across categories and its document pages retain the source category/procedure heading. The adapter follows the view's `Next` link, fetches notice detail pages, and deduplicates by stable document URL identity. Notice IDs use the Gádor namespace plus the published Domino document identifier.

The historical database is offered as a separate public mirror, so it was attempted in addition to the active list. In this environment the municipal CMS pages returned an HTML `Request Rejected` interstitial, and direct reads of the dedicated archive database returned the same denial (HTTP connection completed with an HTML 250-byte rejection page). The official historical entry point is therefore documented as a real coverage gap rather than treated as an empty archive. These official public endpoints are the legitimate alternatives checked; the readable active municipal mirror still yielded records. The adapter marks the capture truncated whenever the archive fails, the active view cycles, a page fails, or a cap is reached.

## Live capture

Capture was run through `municipio.anuncios_runner.update` with `manifest._output_dir` set to this job's `evidence/` directory. Output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Result: `status=ok`, 126 notices captured, all with shared-pipeline `clase=pendiente`.
- Requests/clicks reported by the reader: 129 total: 2 active list pages, 126 unique notice detail pages and 1 attempted archive listing. The active view's second page repeated the same `Start=19.3.1` cursor and document; its `Next` link led to the same URL again. The loop guard stopped pagination and marked the snapshot incomplete.
- The archive listing was attempted at the dedicated archive URL above and rejected. Thus `truncated=true` / `complete=false`; prior or later notices must not be retired based on this read.
- Explicitly documented publication dates are retained as ISO `YYYY-MM-DD`: 40/126 records have one, from 2009-10-12 through 2026-12-11. The source also exposes modification dates on 37/126 records; 73 records have additional explicitly mentioned dates preserved with their source text (363 date mentions total).
- Source category and procedure headings are present on all 126 detail pages and are retained verbatim (examples include `Empleo Público / Oposición`, `Normas / Planeamiento Urbanístico`, and `Pleno / Extracto de Sesión`). This includes non-urbanism categories without keyword or date filtering.
- The detail pages expose 339 attachment links across 88 notices. Expediente references were not explicitly exposed in the sampled/parsed detail pages, so the field is left empty. Descriptions are retained where the page exposes body text (69 records).

The general provincial BOP is a separate feed and is not included. The separate Plataforma de Contratación del Sector Público profiles are also outside this municipal-board capture; the board itself includes municipal procurement notices and those are captured in the same union as every other board category.

## Projects and other feeds

No reliable project/urban-planning feed with a complete structured list of plan records was verified. The Ayuntamiento's [Plan de Acción Local / Agenda Urbana page](https://www.gador.es/Servicios/cmsdipro/index.nsf/informacion.xsp?url=plan-de-accion-local-de-gador) links planning-related documents and reports the need to renew its urban-planning instruments, but it is a document page, not a feed of live municipal projects. The notice board's `Normas / Planeamiento Urbanístico` category is included in announcements and should not be transformed into a separate project inventory without a verified project feed. Accordingly `proyectos.enabled=false`.

`licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false`. No public complete granted-licence register or verified municipal schedule feed was found.
