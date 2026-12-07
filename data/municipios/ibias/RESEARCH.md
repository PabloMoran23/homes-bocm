# Ibias: notice board and planning source research

Research and live capture: 2026-12-06.

## Official notice sources

- Municipal electronic seat: https://ibias.sedelectronica.es/info.0
- Official public notice board (Gestiona): https://ibias.sedelectronica.es/board/
- Official municipality website: https://www.ibias.es/
- Each captured notice links to its official document preview at `https://ibias.sedelectronica.es/preview-document/<document-UUID>`. The preview page embeds the corresponding PDF at `/preview/pdf/...pdf` where the published document is available.

The home page identifies the municipality's seat and exposes a recent-notices section. The dedicated `/board/` list is the relevant official publication source, so it is read through the shared Gestiona reader. The live board exposed 14 rows in one initial response; there was no “Mostrar más” control or pagination request. No separate public archive or historical board list was linked from the board page or the municipal home page during this review. The board preview links expose the published documents; there is no separate municipal gazette archive identified. A general BOPA feed and independent procurement service are not part of this municipality-specific capture.

## Live capture

The capture was run with `municipio.anuncios_runner.update` and the manifest output directory set to `evidence/`.

- Result: `ok`; 14 notices; 0 pagination clicks; `truncated: false`; state `complete: true`.
- Pages visited: `https://ibias.sedelectronica.es/board/` (one page). No continuation page was offered.
- Every row had an official document preview URL, title, expediente, category, procedure, description, and documented publication date. All 14 source categories were `Anuncios`; 6 procedures were `Procedimiento Genérico`, 6 `Subvenciones Solicitadas a Otra Administración`, 1 `Modificaciones Presupuestarias`, and 1 `Alteraciones de Bienes`.
- All 14 had publication dates, from `2026-01-08` through `2026-12-05`; none exposed a distinct end date in the board list.
- The set includes non-urbanism material such as the mobile recycling point notice, the 2026 household pig-slaughter notice, the 2026–2027 employment plan documents, and the municipal electoral census. No subject filter is applied.
- The shared reader exposes the official preview URL. Its preview pages embed the published PDF; those PDF URLs are not separately extracted into attachment fields by the shared reader.
- Capture evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning output

The Principado's official [planning and urban-management registry viewer](https://www.asturias.es/temas/vivienda-territorio/gestion-urbanistica-y-registro-planeamiento/visor-gestion-urbanistica) says it covers current and in-process planning and links to the registry document store. The official [BOPA issue dated 1999-02-27](https://www.asturias.es/bopa/1999/02/27/19990227.pdf#page=32) publishes Ibias's Normas Subsidiarias. The municipal project output keeps that verifiable planning instrument as a record, dated only to the issue date shown in BOPA (`evidence/proyectos.jsonl`, one record). The registry viewer is the official source for current/in-process status; it is a registry/visor, not a feed of individual building licences.

The municipality has no verified public granted-licence register in the reviewed sources, so `licencias.enabled` remains false. There is no verified municipal publication schedule, so `schedule.enabled` is false. Missing geometry is not jittered.

## Partial coverage

No live gap was detected in the accessible current board response: all offered board rows were captured and it was a confirmed populated Gestiona board. The board does not expose a linked archive, so this adapter captures the current public list, not removed historical notices. The general BOPA and procurement services remain out of scope except where the municipality republishes an item in its dedicated board.

Parser verification: `python -m unittest municipio.test_ibias` passes all 3 tests, covering a non-urbanism notice and multi-page pagination.
