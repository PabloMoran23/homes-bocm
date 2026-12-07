# Astudillo source research

## Official announcement capture

- Official municipal board: [Astudillo sede, Tablón de anuncios](https://astudillo.sedelectronica.es/board/).
- Platform: Gestiona (`astudillo.sedelectronica.es`). The manifest enables announcements and points to this exact public board URL. Capture uses the shared `municipio.gestiona_board.read_board` reader, which follows Gestiona's session-bound “Mostrar más” pagination without filtering by category, topic, or date.
- Live read on 2026-12-06: one board page, one current row, zero pagination clicks, one notice, `truncated=false` and `complete=true`. The page showed no archive link, filter, or further-page control, so no public board archive was offered on the page inspected.
- Notice captured: “Acta constitución tribunal y segundo ejercicio”; published 2026-11-26; expediente `29/2026`; procedure `Selecciones de Personal y Provisiones de Puestos`; source category `Anuncios`; description “Acta constitución Tribunal calificador y segundo ejercicio - Dos plazas de operarios usos multiples”. The date was explicitly displayed as `26-nov-2026` in the official document detail and is normalized in the capture as `2026-11-26`.
- Official record: [notice detail](https://astudillo.sedelectronica.es/preview-document/d1dfc5ab-a283-4ac0-9205-35ae13da86e8). Its page exposes a PDF in an iframe: [published PDF](https://astudillo.sedelectronica.es/preview/pdf/SwMxWWwkKzvjlkYGh4paJp2GPiB701HHuJD35cOAi8v7PQw3R_NbSH0GfGFFzdlPo2Rn18mtCx9VJkW33IP5UGxBcahb6P1Bdm4H3A-xDMy1fAsWugk9alp58si0GxqHgmb47syKYY30r_3RrBSKly8Mw-H0CjB4Ak1SYLjEBz0.pdf). The standard shared reader preserves the official detail URL as the row's `url`.
- Evidence saved under `evidence/`: `board-page-1.html`, `notice-preview.html`, `anuncios.jsonl`, and `anuncios_state.json`. The JSONL capture has one pending-classification row and a stable Gestiona source/document ID.

## Other official pages checked and scope

- [Sede transparency portal](https://astudillo.sedelectronica.es/transparency) loads a separate transparency index, not a second notice board or a dated notice archive. Its table is not combined with the official board capture.
- [Sede contractor profile](https://astudillo.sedelectronica.es/contractor-profile-list) is the separate procurement service; it is outside this municipal-board capture.
- The sede's `/normative`, `/sitemap`, and `/info` paths returned redirect loops in the public read attempt. No separate gazette or archive page was verified through them.
- The general [Boletín Oficial de la Provincia de Palencia](https://www.diputaciondepalencia.es/servicios/boletin-oficial-de-la-provincia) is not ingested: it is the general provincial gazette, not a dedicated Astudillo board or issue archive. This does not make the municipal board incomplete.

## Planning and other feeds

- The sede catalog exposes “Urbanismo y Vivienda” as a service/trámites area, not as a public register of plans or planning decisions. The municipal website's `/urbanismo/` route did not resolve to a planning feed during inspection. No verifiable municipal or dedicated official planning feed was found; therefore `proyectos.enabled` is `false`, and no planning records are inferred from notices.
- `licencias.enabled` and `schedule.enabled` remain `false`; missing-coordinate jitter is disabled. No coordinates or dates have been inferred.

## Validation

- `python -m unittest municipio.test_astudillo`: 3 tests pass. Tests cover a non-urbanism employment notice, terminal pagination after a second Wicket page, and official PDF link extraction.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to the absolute `evidence/` directory returned `status=ok`, `rows=1`, `clicks=0`, `truncated=false`.
