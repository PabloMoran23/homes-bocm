# Juneda: official notice board research

## Sources and scope

- Primary official municipal board: [Seu Electrònica Juneda — Tauler d'anuncis](https://juneda.eadministracio.cat/board/). The page identifies the site as an esPublico Gestiona portal. It is the authoritative live board used by the shared `municipio.gestiona_board` reader.
- The [seu-e.cat notice-board information page](https://seu-e.cat/ca/web/juneda/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) directs users to the electronic seat's e-Tauler. The page returned HTTP 403 to this capture environment, so it was used as corroboration, not as a second data feed. The official board itself was publicly readable.
- The municipal [eBando page](https://www.juneda.cat/viu/ebando/) describes community announcements, activities, and other information. It exposed no structured public notice archive or records list during inspection, and describes a broader community communications service rather than the official statutory e-Tauler. It is useful for community updates but was not treated as an official notice-board mirror.
- No separate municipal issue archive was exposed from the official e-Tauler page. The general BOP de Lleida and independent procurement service are outside this municipal-board capture; no completeness claim is made for those separate feeds.

## Live capture

Captured on 2026-12-05 using `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. The public board returned 10 notices. The reader visited the initial board page and made one “Mostrar més” Wicket/AJAX request; that request returned no additional rows and no continuation link. The reader reported `clicks: 1`, `truncated: false`, `complete: true`.

All 10 records had an explicitly published date, expediente, procedure, category, description, document UUID, and official preview-document URL. No record exposed a separate end date. Publication dates range from 2025-01-28 through 2026-11-20. Procedures represented include urban actions (3 records), tax roll (2), generic procedure (2), subsidy (1), personnel selection (1), and elections (1). Thus the captured notices include non-urbanism subjects and the capture is not filtered by topic.

The capture artifacts are preserved in `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and `evidence/board-page-1.html`. The listing is the board's currently exposed public set; no older archive was linked from it. The inaccessible seu-e.cat page is a discovery/corroboration gap only; the working authoritative board was read successfully.

## Planning and other feeds

The official board includes notices concerning urban actions, but it is a live notice board rather than a verified comprehensive planning/project inventory. No independent reliable planning feed was verified, so `proyectos.enabled` is false. The manifest also keeps `licencias.enabled`, `schedule.enabled` false and `geocode.jitter_missing` false. The standard project output therefore remains separate from the complete municipal notice capture.

## Validation

The regression test `municipio/test_juneda.py` exercises two reader pages and confirms that a non-urbanism water-supply notice is retained alongside a planning notice. It verifies the page request, fields, stable Gestiona identity, and completion state.
