# Alcántara — research and source coverage

## Notice capture

- Official municipal sede: [https://alcantara.sedelectronica.es/](https://alcantara.sedelectronica.es/)
- Official public notice board: [https://alcantara.sedelectronica.es/board/](https://alcantara.sedelectronica.es/board/)
- The sede identifies itself as Gestiona and links to this board under its public “Publicidad” section. `anuncios.enabled: true` and `anuncios.board_url` point to the official board; the shared `municipio.gestiona_board.read_board` reader handles its Wicket “Mostrar más” pagination.
- The board has no archive/history link in its public navigation. The live reader visited the initial page and one AJAX continuation page, reached the end marker, and returned `truncated: false`.
- Capture result on 2026-12-06: 19 notices, complete. All 19 have a title, publication date, expediente, category, procedure, description, and official `preview-document` URL. Publication dates range from `2026-01-14` through `2026-11-25`; the source did not expose an end date for any of the 19. Categories: 11 “Ayudas y Subvenciones”, 8 “Anuncios”. Procedures: 11 “Subvenciones Solicitadas a Otra Administración”, 4 “Gestión de Archivo y Documentación”, 3 “Procedimiento Genérico”, 1 “Licencias Urbanísticas”. No subject filtering is applied; for example the feed includes subsidy, municipal record, and urban-licence notices.
- A preview-document link is retained for every notice. The preview page embeds the source document and offers a download action. Direct attachment URLs are inside those per-notice preview pages and are not separately extracted by the shared reader.
- Public source evidence from the successful capture is in the workspace `evidence/` directory: `gestiona-board-page-1.html`, `gestiona-board-page-2.html`, `anuncios.jsonl`, and `anuncios_state.json`.
- The provincial BOP is a general provincial gazette, not a dedicated Alcántara issue archive or municipal board. It is not treated as a municipal capture feed. Useful official reference: [BOP Cáceres](https://bop.dip-caceres.es/).
- The municipality’s public site links back to the same sede board and separately lists its general contractor profile. That procurement service is not a municipal notice board and is outside this capture. Useful link: [Municipal website](https://www.alcantara.es/).

## Planning output

- A verified planning feed is available in the Junta de Extremadura’s SITEX municipal planning register: [SITEX planning consultation](https://sitex.juntaex.es/SITEX/planeamiento). The Alcántara selector is `227`; the public page submits it to `https://sitex.juntaex.es/SITEX/ptofiguras/listadoresultadossigcat` as `municipioseleccionado=227`.
- `proyectos.enabled: true` captures the 20 records exposed for Alcántara as normal project output, separate from the notice board. The records cover the municipal planning tree, including vigente, en trámite, and no vigente items. SITEX provided 11 explicit approval-publication dates from `1985-01-24` through `2025-11-28`; 9 records had no date in their listing and retain `fecha_publicacion: null`. No geometry was published in this list, so none is inferred.
- Evidence includes `evidence/sitex-planeamiento-alcantara.html` and `evidence/proyectos.jsonl`.
- Complementary municipal page: [Planeamiento urbanístico Alcántara](https://www.alcantara.es/index.php/ayuntamiento/noticias/planeamiento-urbanistico-alcantara), dated 2022-05-06, with a SITEX link. It is general planning information rather than an additional notice board.

## Other coverage

- `licencias.enabled: false`: no verified public register of granted building or activity licences was found; application procedures are not a register of granted licences.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alcantara` passes 2 deterministic tests. Tests cover a non-urbanism notice, two-page pagination, and preservation of SITEX planning status and an explicit ISO date.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/` returned `status: ok`, 19 rows, 1 click, `truncated: false`; state has `complete: true`.
- Live SITEX project capture wrote 20 project rows.
