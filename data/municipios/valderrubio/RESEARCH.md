# Valderrubio municipal sources

Research and live capture: 2026-12-06.

## Official notices

- The official municipal website, [ayuntamiento.valderrubio.org](https://ayuntamiento.valderrubio.org/), links its electronic office and notice board to [the Valderrubio Gestiona board](https://ayuntamientodevalderrubio.sedelectronica.es/board/). The board is the official municipal list used by this adapter.
- The official website's board entry resolves to the same Gestiona list; no second municipal board or dedicated notice gazette/archive was exposed. The board page had no archive link or pagination control at capture time. Its six current rows were returned by one complete listing page.
- [The municipal electronic-office home](https://ayuntamientodevalderrubio.sedelectronica.es/info.0) is also exposed by the official site. A direct HTTP request during research redirected repeatedly, but the dedicated `/board/` page was reachable and independently captured. The homepage's visible board subset is not a separate source.
- The [Granada Provincial Gazette](https://bop.dipgra.es/) publishes municipal notices, including Valderrubio notices. It is the general provincial gazette, not a dedicated Valderrubio mirror, and is outside this municipal-board capture. Independent procurement services are likewise outside scope.

Live `municipio.anuncios_runner.update` capture used this manifest with `manifest._output_dir` set to `evidence/`. Result: `status=ok`, 6 rows, 0 pagination clicks, `truncated=false` (`complete=true`). The source HTML snapshot is `evidence/valderrubio_board_2026-12-06.html`; parsed output and state are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

All six live rows supplied a title, publication date, expediente, original category and procedure. Each also had a preview-document URL; descriptions were present where the source supplied them. All publication dates were retained as ISO dates:

| Publication date | Title | Category | Procedure | Expediente |
| --- | --- | --- | --- | --- |
| 2026-12-02 | DECRETO 2026-0754 [DECRETO ALCALDIA bases campaña Bingo comercial 2026] | Anuncios | Fomento de la Actividad Económica | 1746/2026 |
| 2026-11-27 | Anuncio de la convocatoria | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/5 |
| 2026-11-26 | Anuncio de la convocatoria | Órganos de gobierno | Convocatoria de La Junta de Gobierno Local | JGL/2026/20 |
| 2026-11-11 | DECRETO 2026-0677 [Resolución de Alcaldía Aprobación definitiva Subvenciones Asociaciones 2026] | Anuncios | Concesión de Subvenciones | 1473/2026 |
| 2026-11-05 | EDICTO CIFRAS ELECTORES CENSO CERRADO MES DE SEPTIEMBRE 2026 | Anuncios | Certificados o Informes | 1587/2026 |
| 2026-10-23 | CANDIDATOS A JURADOS | Anuncios | Elecciones | 1530/2026 |

The capture contains notices in multiple subjects, including subsidies, local government, electoral/census information and jury selection; no keyword or category filters are applied. Historical notices no longer exposed in the current board listing cannot be enumerated from an archive because none was offered by the board page.

## Planning, licences and schedules

The municipal site and electronic-office transparency area expose individual documents and references related to planning, but research did not verify a dependable, browsable municipal planning inventory/feed suitable for ongoing project capture. For example, the BOP carries a 2018 PGOU advance notice, and a 2025 municipal climate-plan notice points to a document in transparency; these are individual notices/documents rather than a maintained planning feed. Therefore `proyectos.enabled` remains `false`. The general BOP is useful for research but is not ingested as a municipal feed under this scope. No reliable public register of granted licences or public schedule was verified; `licencias.enabled` and `schedule.enabled` remain `false`. Missing geocodes are not jittered.
