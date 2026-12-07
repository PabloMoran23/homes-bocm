# Ateca: research and capture notes

## Official sources

- Municipal electronic notice board: <https://ateca.sedelectronica.es/board/>. The Ayto. de Ateca homepage links to its electronic seat, and the seat page labels this listing “Tablón de anuncios”. The board is Gestiona, so capture uses `municipio.gestiona_board.read_board` through the shared reader.
- Ayuntamiento homepage: <https://aytoateca.es/>. Its navigation links “Normas Subsidiarias Municipales” to the municipality-specific SIUa archive query below.
- SIUa planning archive for Ateca (INE 50038): <https://idearagon.aragon.es/archivoSIUa/index.jsp?CMUNIINE=50038>.
- ICEARAGON municipal download catalogue: <https://icearagon.aragon.es/fichaDescarga/fichaDescarga_50038.html>. It exposes “Planeamiento Urbanístico del Municipio de Ateca: Clasificación de suelo, Uso global” and a SHP download: <https://icearagon.aragon.es/datosdescarga/descarga.php?file=planeamiento/geodatos/50038.shp.zip>. The catalogue dates this data to 2022. The adapter exposes the plan record in the regular projects output; it does not claim that this is a feed of individual planning cases, and it does not assign a publication date or geometry.

The municipal homepage also links to the general BOP Zaragoza and BOE, but these are general gazettes, not a dedicated Ateca board or municipal issue archive. They are outside this capture. Their notices are not needed to make the municipal board complete. No separate municipal archive or additional dedicated official mirror was exposed by the examined board and homepage pages. The official `/info.0` page redirected in a loop during the local check; the board itself was publicly readable.

## Live board capture

Capture ran on 2026-12-06 through `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`. It read the official board once, followed zero “Mostrar más” requests, returned 5 notices, and reported `truncated: false` (`evidence/anuncios_state.json`). Every row is left pending classification. The source gave category `Anuncios`, procedure, expediente, description and explicit publication date for all five; each row has a stable Gestiona document ID and official preview URL. The five source dates range from 2026-11-12 through 2026-11-27:

| Publication date | Expediente | Title | Procedure |
| --- | --- | --- | --- |
| 2026-11-27 | 884/2026 | report_PEol 253_BOE Levantamiento Actas Previas | Procedimiento Genérico |
| 2026-11-23 | 678/2026 | Anuncio de aprobación definitiva | Aprobación o Modificación de Ordenanza Fiscal Reguladora |
| 2026-11-16 | 834/2026 | Anuncio de aprobación inicial en el BOP | Modificaciones Presupuestarias |
| 2026-11-16 | 856/2026 | Edicto de notificación colectiva de liquidaciones y Anuncio de cobranza | Padrón Fiscal |
| 2026-11-12 | 570/2025 | Anuncio BOP | Planificación y Ordenación de Personal |

The full captured records and state are preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. Raw public page evidence is saved in `evidence/ateca-board-source.html`, `evidence/ateca-ayuntamiento-home.html`, `evidence/ateca-siua-archive-source.html` and `evidence/ateca-icearagon-catalogue.html`. The one-record plan output was also generated at `evidence/proyectos.jsonl`. The evidence directory is a local capture artifact, not part of the adapter source files.

## Coverage limits and verification

- The board returned a verified nonempty listing and the shared reader declared it complete. It exposed no further-page control at capture time. This describes the currently exposed board only; no separate public historical archive was found.
- The municipal homepage links to the SIUa archive, but the SIUa endpoint is a JavaScript application and did not expose a readable record list to the anonymous HTTP client. ICEARAGON does expose a municipality-specific planning dataset, so the projects adapter records that official instrument and links the available vector file. Project geometry and document publication dates were not verified.
- No separate public register of granted licences was verified. Licences and schedule remain disabled; missing-coordinate jitter is disabled.
- The board and homepage returned HTTP 200 in the local capture. `/info.0` failed with an infinite HTTP redirect, and `/urbanismo` on the municipal homepage returned HTTP 404; neither was used as a capture feed. Public page evidence: <https://ateca.sedelectronica.es/board/> and <https://aytoateca.es/>.
- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ateca` passes (2 tests), covering a non-urbanism employment notice and two-page pagination with the Gestiona reader.
