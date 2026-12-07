# Doneztebe / Santesteban

## Official sources and coverage

- Municipal electronic notice board: <https://sedeelectronica.doneztebe.es/tablondeanuncios/>.
- Public archive view (all areas, no text search): <https://sedeelectronica.doneztebe.es/tablondeanuncios/default.aspx?pub=false>.
- Official RSS for published notices: <https://sedeelectronica.doneztebe.es/tablondeanuncios/tablon_rss.aspx>.
- Notice details and their public files are linked from the board at `anuncio.aspx?id=...` and `documento.aspx?id=...` on the same official host.
- The e-office home page links to the notice board and separately to the Navarra contracting portal and Plataforma de Contratación del Sector Público. Those are separate procurement services, not municipal boards, so they are not included. The Boletín Oficial de Navarra is a general provincial gazette, not a dedicated Doneztebe issue archive, so it is not merged into this capture.

The capture reads the unfiltered published list, the four public archive pages using the board's ASP.NET page selector, and RSS. It visits every detail page in the resulting union and retains source HTML/XML in `evidence/source/`. It does not filter by topic, area, year, or keywords. The board offers area labels (Acuerdos y resoluciones municipales, Bando, Convocatorias y concursos, Edictos, Empleo público, Otras AAPP – Gobierno de Navarra, Otras AAPP – Otros, and Otros anuncios), but the individual published list/detail pages do not identify which area applies to each notice. No per-notice category or procedure is fabricated.

## Live capture

Live read performed on **2026-12-06** through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to the provided `evidence/` directory.

- Current published list: 6 notices.
- Public archive: 4 pages, with 30, 30, 30, and 9 notices (99 archive notices).
- RSS: 6 items, overlapping the current published list.
- Deduplicated union: **105 notices**, 105 stable unique IDs; all 105 detail pages responded.
- Requests/pages visited: 111 responses total (current list 1, archive list 1 plus 3 page postbacks, RSS 1, detail pages 105). `clicks: 3`, `truncated: false`, `complete: true`.
- Publication/exposure start and end dates are present for 105/105 notices. Start dates range **2023-03-30** through **2026-12-04**; end dates range from 2023 to 2027. The RSS reports the six current notice publication dates, from **2026-11-03** through **2026-12-04**.
- Official notice codes are present for 105/105 detail pages. The source returned 153 attachment links across the notice set. The notice detail pages provided no non-empty description, category, procedure, or expediente value in this capture.
- The sample includes public-finance notices, jury-candidate notices, executive notifications, and an initial approval for a special plan; no category was excluded.
- Evidence: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and 111 source responses in `evidence/source/`.

## Planning and other feeds

Doneztebe's board is the verified source for notices exposed to the public, including planning notices. The official Gobierno de Navarra [urbanism information page](https://gobiernoabierto.navarra.es/es/transparencia/informacion-materia-urbanismo) links to the [Sistema de Información Urbanística de Navarra (SIUN)](https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html), and the official [municipal planning inventory](https://datos.gob.es/es/catalogo/a15002917-inventario-de-planeamiento-urbanistico-municipal-vigente1) describes current instruments and their final BON publication. These sources are registers of instruments in force, not a reliable feed of active municipal project records. Therefore `proyectos.enabled` is false; public planning notices remain included in the complete notice capture. No independent municipal licencias register or schedule was verified (`licencias.enabled: false`, `schedule.enabled: false`).

The unrelated official procurement links are useful for users looking for tenders, but they are outside this municipal-board capture: <https://portalcontratacion.navarra.es/> and <https://contrataciondelestado.es/>.
