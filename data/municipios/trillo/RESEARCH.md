# Trillo — municipal notice and planning source research

## Notice capture

- Primary official source: [Tablón de anuncios de la Sede Electrónica de Trillo](https://trillo.sedelectronica.es/board/). The sede identifies itself as the electronic office of Trillo and renders the municipal board with the Gestiona `AdvertisementBoardListPanel` and “Mostrar más” pagination. The adapter uses the shared Gestiona reader with `anuncios.enabled: true` and this exact board URL.
- Official entry point: [Sede Electrónica de Trillo](https://trillo.sedelectronica.es/info.0). It exposes the same board at `/board/`; the homepage panel shows only recent records and is not a separate complete list. The [municipal website](https://www.trillo.es/web/index.php) links to the electronic office and carries general municipal news, but no second comprehensive public-notice board was found.
- No separate historic/archive board link was exposed by the sede board or its navigation at capture time. The board filter showed “Todos”; the visible list was read through its AJAX “Mostrar más” controls until the control disappeared. The sede's “Archivo” entry is an administrative service/trámite, not an archive of notices.
- The [Boletín Oficial de la Provincia de Guadalajara](https://boletin.dguadalajara.es/) is a general provincial gazette, not a Trillo-dedicated issue archive. It is not unioned into this municipal-board capture. The board itself includes municipal notice entries whose titles refer to BOP publications, and these are captured as board records. The official [Perfil de Contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=c7MtCFJ3OWo%3D) is useful for procurement searches but is a separate procurement service and is not part of this board capture.

## Live read and evidence

Live read performed with `municipio.anuncios_runner.update` on 2026-12-06, writing to the supplied local evidence directory. Evidence files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Pages visited: 3 board pages total (initial page plus 2 “Mostrar más” AJAX requests); 2 clicks; no repeated-page loop or request failure.
- Notices captured: 24; `truncated: false` / state `complete: true`.
- Explicit publication dates: all 24 records have a source date, ranging from `2025-02-14` through `2026-12-04`. Dates were normalized from the board's displayed dates; no dates were inferred.
- Source metadata retained where present: stable Gestiona document ID, preview URL, title, expediente, procedure, original category, description, publication date, and other source cells. Categories in this capture: Anuncios (13), Ayudas y Subvenciones (5), Empleo Público (4), Bandos (2). Procedure values include subsidies, personnel selection, fiscal ordinances, fiscal calendars, normative dispositions, public-space data, budget approval, asset inventory, contracting, urban legality protection, tax roll, and Otros. No category/date filtering was applied.
- Each notice's official preview-document URL is retained. The shared Gestiona reader does not expand the preview page to enumerate any separate attachments, so additional attachment URLs exposed only inside those document previews are not represented in this capture.
- Coverage is the complete public list exposed by the official municipal board at the time of capture. The board presents notices currently listed there; no separate historical archive was found, so this does not claim an archive of notices no longer exposed by the board.

## Planning and other feeds

- The municipal [Vías y Obras / Gobierno page](https://www.trillo.es/web/index.php/equipo-de-gobierno) says the area handles the Normas Subsidiarias (NN.SS.), plans, studies, PAUs, reparcelación and urbanization projects. It describes municipal responsibilities, but does not expose a maintained inventory/feed of current planning projects. The [MIVAU municipal planning database](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Castilla-La%20Mancha.pdf) identifies Trillo's general instrument as Normas Subsidiarias; it is a reference document, not a current municipal project feed.
- The BOP publishes individual Trillo planning acts, including the final approval of Modification No. 14 of the NN.SS. on `2026-04-10` ([BOP notice](https://boletin.dguadalajara.es/boletin/pdf/BOP100420260067.pdf#page=142)). That provincial gazette is not a dedicated Trillo issue archive and does not provide a complete current project inventory. No reliable planning feed was verified, so `proyectos.enabled: false`.
- `licencias.enabled: false`: no reliable public municipal register of granted licences was verified. `schedule.enabled: false`; `geocode.jitter_missing: false`.
