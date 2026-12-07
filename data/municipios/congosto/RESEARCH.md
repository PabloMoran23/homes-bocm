# Congosto (León): capture research

## Official announcement sources

- The municipal [Gestiona electronic notice board](https://congosto.sedelectronica.es/board/) is the capture source configured in `manifest.yaml`. The sede navigation also links to this same board. Its live public HTML contained seven notice rows, each with a document preview URL, and no `Mostrar más` control, page control, archive link, or separate historical archive. The shared Gestiona reader completed one page (0 clicks; `truncated: false`). No subject, category, or date filtering is applied.
- The sede home/info routes (`/info.0` and `/info.1`) returned redirect loops during the local check. The canonical board route remained publicly readable and was used for the live capture. A cached official sede listing was also visible at `https://congosto.sedelectronica.es/info.0` and exposed notices, but no additional board/archive URL.
- A similarly named [Sedipualb@ site](https://congosto.sedipualba.es/default.aspx) exposes a “Tablón de Anuncios Electrónico” link, but its own footer identifies `CONGOSTO - P0900487J`, Calle San Miguel 31, 09124 Congosto (Burgos). That is not Congosto (León), so it is excluded as an unrelated municipality rather than treated as a mirror.
- The legacy municipal site `http://www.congosto.ccbierzo.net/portalBierzo/p_1_principal1.jsp?codResi=29` is linked by municipal directories, but its hostname did not resolve during the local check. No accessible dedicated official notice mirror or public archive was found there.
- The [Boletín Oficial de la Provincia de León](https://bop.dipuleon.es/) publishes general provincial issues that include Congosto entries. It is not a dedicated Congosto board or municipal issue archive, so it is outside this capture. The [state procurement profile](https://contrataciondelestado.es/) is a separate procurement service and is likewise outside the municipal notice-board capture.

## Live capture evidence

Ran `municipio.anuncios_runner.update` with the loaded Congosto manifest and `_output_dir` set to the absolute `evidence/` directory. On **2026-12-06**, the result was `status=ok`, `rows=7`, `clicks=0`, `truncated=false`; state records `complete=true`. The source page snapshot is preserved as `evidence/board.html`, and the runner output is preserved as `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

All seven source rows expose title, preview-document URL, expediente, procedure, original category, description, and publication date. None exposed a separate end date or attachment list in the board row. Publication dates below are the dates explicitly displayed by the board (ISO form):

| Title | Publication date | Expediente | Original procedure | Original category |
|---|---|---|---|---|
| Anuncio de cobranza | 2026-10-06 | 675/2026 | Certificados o Informes | Anuncios |
| 1. BASES CONVOCATORIA AYUDAS A LA NATALIDAD 2026 | 2026-09-09 | 213/2026 | Concesión de Subvenciones | Anuncios |
| BANDO - BASES AYUDA NATALIDAD 2026 | 2026-09-09 | 213/2026 | Concesión de Subvenciones | Anuncios |
| BANDO - ACTIVIDAD CINEGÉTICA 01-09-2026 A 28-02-2027 | 2026-09-02 | 161/2019 | Procedimiento Genérico | Bandos |
| Anuncio BOP. Fiestas locales 2027 | 2026-06-19 | 335/2026 | Fiestas | Anuncios |
| BOP 19-05-2026 - APROBACIÓN PEF | 2026-05-19 | 289/2026 | Planificación Presupuestaria | Anuncios |
| Listado candidatos jurado | 2025-02-10 | 522/2024 | Acceso a la Información Pública | Anuncios |

The capture is the complete visible board response, not a claim about historical notices no longer exposed by the source. Since the official board did not expose a public archive or additional pages, no archive records could be added. IDs are stable Gestiona IDs derived from the source host and document UUID.

## Planning and other feeds

No reliable official planning feed with an exploitable public inventory was verified. The portal exposes a [profile-of-contractor link](https://contrataciondelestado.es/) and general transparency access, but not a dedicated planning-register feed. Accordingly `proyectos.enabled` is `false`, `licencias.enabled` is `false`, `schedule.enabled` is `false`, and `geocode.jitter_missing` is `false`. No project dates or coordinates are inferred.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_congosto` ran **2 tests successfully**. Tests preserve a non-urbanism notice and exercise the shared reader across a synthetic second page; the live board currently has a single page.
