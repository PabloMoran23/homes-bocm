# Torija: sources and capture

## Official notices

Primary source: [Sede Electrónica de Torija](https://torija.sedelectronica.es/) and its [Tablón de anuncios](https://torija.sedelectronica.es/board/). The board is an esPublico Gestiona board, so the manifest enables announcements and points `anuncios.board_url` to the official board; the shared `municipio.gestiona_board` reader handles the Wicket pagination protocol. The board listing labels its selector **“Mostrando: Todos”** and is an all-subject public list. The captured rows include a school-material subsidy and two municipal ordinances, confirming that capture is not limited to planning notices.

I also checked the [official municipal website](https://torija.com/) for another dedicated board or a public board archive. It links users to the electronic seat; no separate official municipal notice archive or additional dedicated mirror was exposed. The board page displayed three rows and no “Más publicaciones”/pagination control on the capture date. Its “Todos” selector was visible; an archive-only view was not exposed in the public page. This captures the currently exposed board, not a historic notice archive. The [BOP de Guadalajara](https://boletin.dguadalajara.es/) is a general provincial gazette and is outside this municipal capture; municipal notices mirrored on Torija’s own board are included. Torija Informa/Bandomovil is a municipal communications feed, not a dedicated official notice-board mirror, and was not treated as an additional board source. The separate procurement service is also outside the board scope.

## Planning and other feeds

No reliable public municipal planning feed was verified. The official website and electronic seat expose information and individual documents but no complete public planning register/feed suitable for normal project output. Therefore `proyectos.enabled` is `false`; coverage of planning publications comes only from the all-subject notice board, not a planning-project inventory. Licences and schedule are disabled, and missing geocodes are not jittered.

## Live capture record

Executed `municipio.anuncios_runner.update` with the loaded manifest’s `_output_dir` set to `evidence/`.

- Official board requests/pages: 1 initial board page; 0 “Mostrar más” requests because no pagination control was exposed.
- Result: 3 notices, `truncated: false`, `complete: true`.
- Explicit publication dates, normalized from the board: `2026-12-03` (school-material subsidy) and `2026-11-12` (two ordinances).
- Available source metadata: title, stable Gestiona document UUID/ID, absolute preview URL, expediente, procedure, original category, description, publication date. No end date, attachment URL, or additional file links were present in the list rows.
- Every capture is marked `clase: pendiente` by the shared pipeline. Raw output and state are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The public [board page](https://torija.sedelectronica.es/board/) returned HTTP 200 on 2026-12-06 and produced notices. The reader’s pagination was tested deterministically with a two-page Wicket fixture; a separate test confirms non-urbanism employment notices are retained.
