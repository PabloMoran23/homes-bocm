# Rioja (Almería): public notices and planning sources

## Notice capture

The configured primary source is the [Ayuntamiento de Rioja Gestiona electronic board](https://sede.rioja.es/board/). The official seat links its “Tablón de anuncios” here. The board is an all-subject municipal list; it exposes notice title, publication date, expediente, procedure, original category and description, with a preview-document URL. The manifest enables announcements and points to this official URL, so the shared Gestiona reader handles pagination and keeps every row pending classification.

The live capture was run with `municipio.anuncios_runner.update` and `manifest._output_dir` set to the supplied `evidence/` directory. It returned 11 notices, made one “Mostrar más” request after the first page, and reported the active board complete. The retrieved notices carry publication dates from **2026-08-24 through 2026-12-01**. Original categories: Órganos de gobierno (5), Ordenanzas y reglamentos (4), Anuncios (2). All 11 include title, source URL, procedure, category and publication date; descriptions and expediente values are present. No end dates or attachment lists are separately exposed in the board rows; each row’s official preview-document link is retained. The capture has no subject or date filters.

The Diputación de Almería hosts a second official municipal listing at [Rioja’s legacy Diputación Tablón de anuncios](https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablon_view_entidad_rol.xsp?p=Rioja), reached from the Rioja municipal web presence. Direct read-only retrieval returned an anti-bot TSPD CAPTCHA page (“What code is in the image?”), not the listing. The same legacy service’s [municipal profile board](https://www.rioja.es/Servicios/cmsdipro/index.nsf/tablon_view_perfil.xsp?p=Rioja) is also exposed as a link, but likewise returned the challenge on direct retrieval. Responses are preserved in `evidence/legacy-board-response.html`. This leaves the legacy mirror and any archive exposed through it unverified; the 11-row capture is complete for the accessible active Gestiona board only, not a claim that the blocked mirror/archive was enumerated.

The municipal homepage also displays recent notices, but links into this board ecosystem rather than providing a separately paginated, comprehensive feed. The [general BOP de Almería](https://www.dipalme.org/Servicios/Boletin/) is a province-wide gazette, and the municipal site’s procurement profile is a separate contracting feed; neither is included in this municipal-board capture. The Diputación-hosted Tablón is mentioned because it is a dedicated Rioja list, unlike those unrelated feeds.

Evidence retained: `evidence/board-page-01.html` is the first board response, `evidence/board-page-02.html` the continuation response, `evidence/board-pages.json` lists both visited request URLs, and the generated `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` contain the capture and reader state. The continuation response explicitly hides the “Mostrar más” control, which is why the active board state is complete.

## Planning and other outputs

The official seat’s all-subject notice board is the only verified public source found that reliably exposes municipal planning notices as rows. No dedicated searchable planning feed or full planning-document inventory was verified. Therefore `proyectos.enabled` is false; planning notices that the municipality publishes on its board remain in announcements. No public complete granted-licence register was verified, so `licencias.enabled` is false. `schedule.enabled` remains false and `geocode.jitter_missing` is false.

## Tests

`python -m unittest municipio.test_rioja` passed (2 tests). The fixtures verify a non-urbanism employment notice, preservation of its original category/date/source URL, and pagination with duplicate elimination across pages.
