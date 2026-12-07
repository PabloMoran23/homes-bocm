# Lagartera (45082)

## Official notices

- Primary source: [Sede Electrónica de Lagartera – tablón](https://lagartera.sedelectronica.es/board/). The verified public board is Gestiona; the adapter is configured to use the shared `municipio.gestiona_board.read_board` reader, with `anuncios.enabled: true` and this official board URL.
- The board response at capture time presented 10 current rows spanning source categories such as “Ayudas y Subvenciones”, “Anuncios” and “Empleo Público”. The shared reader retained every row regardless of category. Dates exposed as day/month/year were normalized to ISO form; other available fields include title, file number, source procedure/category, description and official document preview URL.
- [Sede home](https://lagartera.sedelectronica.es/) also links to the board. The town’s [Lagartera Informa/Bandomovil service](https://www.bandomovil.com/lagartera) republishes some municipal alerts and links to notices, but is a communication channel rather than a dedicated official board mirror with a complete record archive. It was not used as a second notice feed, to avoid inventing archival completeness. The sede board already publishes municipal notices, including employment and financial notices.
- The [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) is a general provincial gazette, not a dedicated Lagartera issue archive, so it is outside this municipal capture. Independent procurement services are likewise outside scope.
- The public board exposes a current list of 10 items. No separate public historical/archive list was found in the municipal sede during this review. The live reader reached the end of the currently exposed list without truncation; older expired announcements may therefore not be represented if Gestiona removes them from `/board/`.

## Planning and other feeds

- No reliable official, current municipal planning-project feed was verified. The municipal site offers an Urbanismo area and application forms, while search results expose historical planning regulations in the provincial gazette; neither supplies a current, structured project register. Therefore `proyectos.enabled: false`. Licences remain disabled and schedule capture is disabled as requested. No coordinates were inferred.

## Capture evidence (2026-12-06)

- Public GET `https://lagartera.sedelectronica.es/board/` returned HTTP 200 and a Gestiona board page. The shared reader visited the initial page and made 0 “Mostrar más”/Wicket requests because no more-results control was exposed in the board response.
- Live local capture via `municipio.anuncios_runner.update` wrote 10 notices to `evidence/anuncios.jsonl` and state to `evidence/anuncios_state.json`; no page failures or truncation were reported. Dates available on the live rows ranged from 2026-02-19 through 2026-11-17. All 10 included document IDs and URLs; source category/procedure and descriptions were retained where supplied by the board.
- Evidence directory: `evidence/`. The public sede home page is also available at `https://lagartera.sedelectronica.es/`; its `/info.0` route redirected repeatedly during verification, so only the public `/board/` endpoint was captured.
