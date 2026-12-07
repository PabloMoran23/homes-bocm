# Jérica — research and capture notes

Capture reviewed on 2026-12-06 using anonymous, read-only HTTP requests. Source responses and notice/project output are retained under the job's `evidence/` directory.

## Notice sources

- Official municipal notice board: [https://jerica.sedelectronica.es/board/](https://jerica.sedelectronica.es/board/). The municipal site's **Tablón de Anuncios** navigation points here. This is a Gestiona board, so the manifest enables the shared `municipio.gestiona_board` reader at this exact URL.
- The live board returned HTTP 200 and four rows. The reader followed zero “Mostrar más” requests; the page exposed no further-page control or public archive. `anuncios_state.json` records `complete: true`, `rows: 4`, `clicks: 0`, and the live capture was not truncated. Four preview-document pages also returned HTTP 200.
- Captured notices span 2025-06-09 through 2026-11-10. All four include explicit publication dates, title, source URL and procedure/category metadata. Three rows concern expediente 229/2025, category **Presupuesto**, procedure **Planificación Presupuestaria**, and description “Aprobación Plan Económico-Financiero 2025-2026”; the fourth is **071-JÉRICA**, category **Anuncios**, procedure **Otros**, dated 2026-11-10. All are left pending classification. The source's identifiers and URLs are preserved by the shared reader.
- The municipal [“Tablón de Anuncios” page](https://jerica.es/index.php/18-ayuntamiento/tablon-de-anuncios) is a Joomla category page; its body says the category has no articles and its Tablón navigation points to the Gestiona board. It did not expose a distinct public notice archive. General site news shown in Joomla modules was not treated as a notice feed.
- The municipal transparency page [2. Normativa](https://jerica.sedelectronica.es/transparency/11c1c7e4-490a-42d0-8467-cfaae8885d26/) reports 0 projects in processing, 25 ordinances/regulations, and 5 other dispositions. This is a separate transparency catalogue, not a board or gazette; the landing page exposes category totals, not publication dates. It is retained as a useful link, not added as a second notice feed.
- The municipality describes [Jérica Informa](https://www.bandomovil.com/jerica) as a mobile information service for bandos and news, but its own [service notice](https://www.jerica.es/index.php/noticias/43-ayuntamiento/103-servicio-municipal-jerica-informa) says the app is not the official channel and identifies the electronic office as official. It is therefore not treated as an official board mirror.
- No dedicated Jérica board hosted by Diputación was found. The general [Boletín Oficial de la Provincia de Castellón](https://bop.dipcas.es/) and the independent [Perfil del Contratante](https://contrataciondelestado.es/) are not municipal-board mirrors and are outside this capture. BOP documents actually posted in Jérica's municipal board remain included as board notices.

## Planning source and regular project output

- The official municipal [Plan General de Jérica](https://www.jerica.es/index.php/vivienda-y-urbanismo/plan-general-de-jerica) states that its consolidated text was approved by the Ayuntamiento Pleno on 2017-07-28. The page links three supporting documents and exposes 11 document categories. The adapter returns this verified planning record with the three direct supporting document URLs.
- The official [UE 7 redelimitación page](https://www.jerica.es/index.php/vivienda-y-urbanismo/redelimitacion-de-la-unidad-de-ejecucion-de-suelo-urbano-ue-7-del-plan-general-de-jerica) publishes an announcement and three supporting documents. The announcement filename explicitly gives 2021-05-17; that date is retained as its publication date. The adapter returns this as a second planning record.
- `proyectos.enabled` remains true. Neither source publishes verified project geometry, so the adapter leaves coordinates and geometry empty and marks the records not publication-ready. The landing pages and all seven directly linked planning PDFs were read successfully (HTTP 200); source HTML and PDFs are retained in `evidence/source_pages/` and `evidence/planning_documents/`.
- No public register of granted building or activity licences was verified. Licences and schedule remain disabled; missing-coordinate jitter remains disabled.

## Evidence and validation

- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` were produced by `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`.
- `evidence/proyectos.jsonl` contains the two planning records from a live adapter capture. `evidence/notice_documents/` retains all four public preview pages. `evidence/source_pages/` retains board, municipal Tablón, planning, transparency, and Jérica Informa responses.
- Parser tests cover a non-urbanism budget notice, the two planning records and explicit dates, and a synthetic multi-page Gestiona response with deduplication. The live board itself has one page, so pagination was not needed for this capture.
