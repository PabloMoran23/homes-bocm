# Vall d'Alba — source research

## Official municipal notices

Primary source: [Tablón de anuncios de la sede electrónica de Vall d'Alba](https://valldalba.sedelectronica.es/board/). The seat is hosted on Gestiona (`valldalba.sedelectronica.es`); the manifest enables notices and pins the official board URL so the shared `municipio.gestiona_board` reader handles the Wicket pagination.

The municipal website identifies this seat as its electronic administration channel. The seat homepage also links to the same `/board/` route. No separate current notice list or dedicated archival list was exposed on the municipal website or in the board's navigation during this review. The board capture does not filter by subject and includes all current rows, regardless of subject/category. A general [Boletín Oficial de la Provincia de Castellón](https://bop.dipcas.es/) and the national procurement platform are separate feeds, so they are not treated as missing municipal board coverage. Where the seat lists a notice/document published in an official gazette, that entry is captured as part of the municipal board.

### Live capture

Ran `municipio.anuncios_runner.update` with the loaded manifest's `_output_dir` set to this job's `evidence/` directory. The capture completed successfully:

- Board page visited: `https://valldalba.sedelectronica.es/board/`.
- Pagination: 1 initial page and 1 successful Wicket “Mostrar más” request; 1 click total. The reader reached the end marker and returned `truncated: false` / `complete: true`.
- Captured: 13 notices, 13 stable Gestiona IDs, 0 duplicate IDs; source evidence is retained in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Explicit publication dates: 13/13, from `2026-03-30` through `2026-12-04`. End dates were not populated by the source for these rows.
- Source metadata available on the rows includes official preview-document URL, title, expediente, procedure, description, and original category when supplied (13/13 in this capture). File attachments are accessible through the source document links. No publication or end dates are inferred.
- Original categories: `Anuncios` (8), `Empleo Público` (5). Procedures: `Padrón Municipal de Habitantes (Modificación de Datos)` (1), `Aprobación o Modificación de Ordenanza Fiscal Reguladora` (1), `Juzgado de Paz` (3), `Certificados o Informes` (1), `Selecciones de Personal y Provisiones de Puestos` (6), and `Planeamiento de Desarrollo` (1).
- Examples verify subject breadth: employment selection, fiscal ordinance approval, judge of peace proceedings, municipal register notice, and a development planning notice.

Parser/pagination tests pass with `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vall_d_alba`.

The notice rows and state file under `evidence/` are the output of the requested live local capture. Board content changes over time, so these counts describe the capture made for this job, not a permanent archive count.

## Planning feed and project output

The Generalitat Valenciana's public [planning status list](https://desarrollo.vaersa.org/Planificacion/LOTUPList) and [municipal detail page for Vall d'Alba](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/256) are useful official references. The public list search result reports Vall d'Alba as `Pendiente`; however, the municipal detail endpoint timed out during direct public read-only verification and no reliable project inventory or downloadable municipal plan could be validated. Therefore `proyectos.enabled: false` is set and no project records are inferred from the status label. The seat's live notice board did contain a planning notice, and it remains included in the all-subject announcement capture.

The official [DOGV issue archive](https://dogv.gva.es/) is a general regional gazette, not a dedicated Vall d'Alba issue archive, so it is outside this municipal capture. It can be useful for legal publication checks, but does not replace the complete municipal notice-board feed.

## Other capture settings

`licencias.enabled: false`, `schedule.enabled: false`, and `geocode.jitter_missing: false`. No municipal licence register, official scheduling feed, or geocodable project inventory was verified for this adapter.
