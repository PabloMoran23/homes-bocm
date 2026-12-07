# Algar (11003): official publication sources

Research and live capture: 2026-12-06. The public pages were fetched over HTTPS without authentication. The source HTML and live capture output are retained under the job `evidence/` directory.

## Municipal notices

- Official municipal notice board: [https://ayuntamientodealgar.sedelectronica.es/board/](https://ayuntamientodealgar.sedelectronica.es/board/). The municipal sede identifies itself as Ayuntamiento de Algar and the page is an esPublico Gestiona `AdvertisementBoardListPanel`; the shared `municipio.gestiona_board.read_board` reader is configured via `anuncios.enabled: true` and this exact `anuncios.board_url`.
- The live read on 2026-12-06 fetched one listing page, found 5 notices, performed 0 “Mostrar más” clicks, and returned `truncated: false` / state `complete: true`. All five were retained with their source document URLs, titles, explicit publication dates, expediente, procedure, original category and description. Original category for all five is `Anuncios`; no end dates were supplied. Captured dates range from 2024-12-23 through 2026-11-11.
- Captured notices: “Edicto inmatriculación finca urbana” (2026-11-11; 1419/2026; Registro de la Propiedad); “BOP 01-2026 EDICTO DE COBRANZA - Oficina Algar- Zona Arcos” (2026-02-11; 196/2026; Procedimiento Genérico); “Oficio exposición edicto Ayto. Algar 01-2026” (2026-02-11; 196/2026; Procedimiento Genérico); “RECAU-13445-2025_T01 Calendario Tributario 2026” (2026-02-11; 197/2026; Colaboración y Delegación de la Gestión Recaudatoria); “Lista definitiva a jurado” (2024-12-23; 1189/2024; Genérico por Concurrencia Competitiva).
- The official municipal homepage at [https://www.algar.es/](https://www.algar.es/) links to the PBOM portal. Inspection of its exposed links did not find a separate official municipal notice list or archive. The sede board exposes the current list and no archive/history control was found. Consequently the capture covers the complete currently exposed board; no separate historical archive is verified. The general [BOP de Cádiz](https://www.bopcadiz.es/) and procurement/profile services are separate feeds, not dedicated Algar board archives, so they are not reported as missing coverage.

## Planning feed and normal project output

- Diputación de Cádiz's official [Algar planning page](https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/algar/) confirms the current general planning instrument as the Normas Subsidiarias de Planeamiento from 1995, partially adapted, and links to the Junta de Andalucía's [SITU@](https://ws132.juntadeandalucia.es/situadifusion/) public planning viewer. This is the verified current planning reference.
- The Diputación's dedicated [PBOM de Algar page](https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/algar/pbom/index.html) says the PBOM work is in Phase 1, “Actos preparatorios”, and exposes a public project page/repository for technical material. Its listed document groups include diagnosis, advance, initial strategic document and summary panels; the inspected page did not expose stable download URLs for those items. The page itself cautions that the hosted work material is for consultation and directs requests for official documents to the Ayuntamiento.
- The adapter emits the two verified inventory records (1995 NN.SS. and the in-process PBOM) in `proyectos.jsonl`, without invented publication dates or geometry. `publication_ready` is false. `licencias.enabled`, `schedule.enabled`, and `geocode.jitter_missing` remain false as required.

## Capture artifacts and limits

- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` are the live output from `municipio.anuncios_runner.update`; the state reports 5 rows and a complete read.
- `evidence/proyectos.jsonl` is the live normal planning inventory output (2 records).
- `evidence/source-pages/board.html`, `municipal-home.html`, `planning.html`, and `pbom.html` preserve the fetched source pages. The planning documents are exposed as web material, but the inspected listing did not provide individually linked document downloads to inventory; the project capture therefore records the authoritative current plan and PBOM project pages, not an exhaustive document-level plan archive.

Validation: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_algar` passes. The deterministic parser test verifies that a non-urbanism notice is retained alongside an urbanism notice across two Gestiona pages.
