# Medellín (Badajoz): official notices and planning coverage

## Sources checked

- Municipal official electronic headquarters and notice board: <https://medellin.sedelectronica.es/board/>. This is a Gestiona board; the manifest enables it and the shared `municipio.gestiona_board` reader follows its Wicket “Mostrar más” pagination. The official headquarters landing page is <https://medellin.sedelectronica.es/info.0>; direct access to that page redirected in a loop during this check, while the board URL worked directly.
- Official municipal website: <https://www.medellin.es/>. The browsed homepage and its linked institutional pages expose municipal information and news, but no second official notice board or a dedicated historic board archive was found. The live board page had no archive selector or archive link. The board capture therefore covers all records exposed by the active board; it does not claim an unpublished historic archive.
- The site links to a Medellín-specific BOP item for its vehicle-parking ordinance: <https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=136753&FechaSolicitada=2022-05-09000000>. The general BOP is a separate provincial gazette, not a dedicated Medellín mirror/issue archive, so it is not merged into this capture. Likewise, the independent procurement service is outside scope. The municipal board itself includes any procurement-related notices it publishes.

## Live capture

Ran `municipio.anuncios_runner.update` with the loaded Medellín manifest and `manifest._output_dir` set to the workspace `evidence/` directory. The capture used only public read access.

- Board: <https://medellin.sedelectronica.es/board/>
- Result: 52 unique notice records; 5 “Mostrar más” requests after the first page; `truncated: false`, `complete: true`.
- Snapshot written to `evidence/anuncios.jsonl`; state written to `evidence/anuncios_state.json`.
- Published dates are explicitly displayed for all 52 records, from 2026-01-21 through 2026-12-04. No end dates were supplied in the listing.
- Every record includes a stable Gestiona ID, a public preview-document URL, document UUID, title, expediente, original procedure, original category, description, and publication date. Attachments are available, where present, through the source document preview; the board listing does not expose separate attachment URLs.
- Original categories: Empleo Público (36), Anuncios (11), Ordenanzas y reglamentos (2), Ayudas y Subvenciones (2), and Bandos (1). No subject filtering was applied. A non-urbanism example in the captured board is “Anuncio por el que se resuelve la concesión de becas escolares 2026-2027” (Subvenciones/Ayudas y Subvenciones), alongside employment and other municipal notices.
- Gestiona’s public board represents notices currently exposed by the board. No separate historic/archive listing was offered by the checked board page. No pages failed or repeated during pagination.

## Planning and other feeds

The municipal homepage and checked institutional pages did not provide a reliable published inventory of planning instruments or planning files. The headquarters catalog’s “Urbanismo y Vivienda” section is a procedure/service catalog, not a publication feed. Consequently `proyectos.enabled` is `false`; there is no verified planning feed to retain as a separate project output. `licencias.enabled` and `schedule.enabled` remain `false`, and `geocode.jitter_missing` is `false`.
