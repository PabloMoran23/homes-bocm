# Rincón de Soto: municipal portal research

## Notice sources

- **Official electronic notice board:** [https://rincondesoto.sedelectronica.es/board/](https://rincondesoto.sedelectronica.es/board/). The Ayuntamiento's official website links to its electronic sede; the sede exposes a “Tablón de anuncios” and the board at this URL. It is a Gestiona board, so `anuncios.enabled: true` and the shared session-aware reader are configured in the manifest.
- **Visited board pages:** the initial `/board/` page and four successive “Mostrar más” Wicket AJAX pages, using the session maintained by the shared reader. The public listing provided repeated pages until no further rows remained.
- **Observed capture:** 42 unique notices; reader reported 4 AJAX clicks and `truncated: false` (complete). Capture artifacts are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- **Available source fields:** all 42 records include a title, stable document UUID/ID, absolute preview URL, expediente, procedure, original category, description, and publication date. Publication dates range from `2022-01-24` through `2026-12-02`. The board did not expose an end date for any of the 42 rows. Dates were normalized from the source's `DD/MM/YYYY` format; none were inferred.
- **Original categories in this capture:** Anuncios (18), Órganos de gobierno (9), Urbanismo (5), Ayudas y Subvenciones (4), Presupuesto (3), Ordenanzas y reglamentos (2), Empleo Público (1). Every row is retained without category or keyword filtering and is marked pending classification by the shared pipeline.
- **Archive check:** the public board page and navigation expose the live board and “Mostrar más” pagination. No separate public historical-board/archive URL or archive listing was found on the sede. The “Archivo” item is in the trámite catalogue, not a public notice archive. This capture therefore covers every row currently exposed by the official board, not a separately offered historical archive.

The general [Boletín Oficial de La Rioja](https://web.larioja.org/bor-portada/boranuncio) and the [Perfil de Contratante / Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) are useful official publication links, but are province-wide or separate procurement services rather than a dedicated Rincón de Soto notice board/archive. They are outside this municipal-board capture. The municipal sede itself links to the procurement profile.

## Planning, licences and schedules

- The municipal [cartographic information page](https://aytorincondesoto.larioja.org/rincon-de-soto/informacion-cartografica) links a “Plan General Municipal de Rincón de Soto” to `http://siu.larioja.org/mapa_municipio.php?cod_ine=125`. Anonymous HTTP and HTTPS reads of that SIU destination returned HTTP 403. The municipal page does not itself publish a downloadable plan record or a project inventory. No reliable publicly accessible project/planning feed could therefore be verified; `proyectos.enabled` is false. Revisit if the Ayuntamiento or SIU provides an accessible feed.
- No public register of granted licences was verified; `licencias.enabled` is false.
- No municipal publication schedule was verified; `schedule.enabled` is false.
- Missing-coordinate jitter remains disabled.

## Verification

The deterministic reader test is `python -m unittest municipio.test_rincon_de_soto`. It covers a non-urbanism employment notice, original metadata/date preservation, stable IDs and a two-page board read. The live capture was run with the requested local virtualenv and `municipio.anuncios_runner.update`, with `manifest._output_dir` set to the workspace `evidence/` directory. Result: 42 records, complete, not truncated.
