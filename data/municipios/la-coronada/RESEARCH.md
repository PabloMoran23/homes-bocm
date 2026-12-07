# La Coronada: municipal publications and planning coverage

## Official notice sources

- Primary source: [La Coronada e-sede notice board](https://lacoronada.sedelectronica.es/board/), linked from the municipality's [official e-sede home](https://lacoronada.sedelectronica.es/info.0). The site identifies itself as an esPublico Gestiona seat. The manifest enables announcements and pins this board URL so the shared `municipio.gestiona_board` reader can follow its session-bound **Mostrar más** pagination. No keyword, subject, category, or date filtering is applied.
- The board exposed two result pages: the initial HTML at `https://lacoronada.sedelectronica.es/board/` and one Wicket AJAX page loaded from the board's session URL. No separate historical/archive control or additional dedicated municipal notice mirror was exposed in the board navigation. The shared reader reached the end (`clicks=1`, `truncated=false`). This is a complete read of the exposed board, not a claim that removed or expired notices are archived there.
- The official municipal website is [lacoronada.net](https://lacoronada.net/). Its inspected homepage links to a contracting profile and the Diputación transparency portal, but it does not expose a separate official notice list/archive. [The Diputación's municipality page](https://www.dip-badajoz.es/municipios/municipio_dinamico/inicio/index_inicio.php?codigo=76) is an information directory rather than a dedicated notice mirror. The municipal transparency entry at [transparenciabadajoz.es](http://www.transparenciabadajoz.es/transparencia.php?codigo=76&anno=2017) is a transparency portal, not an official notice board.
- Useful separate feeds: [BOP de Badajoz](https://www.dip-badajoz.es/bop/) and [Diputación municipal e-licitation](https://licitacionmunicipios.dip-badajoz.es/). They are general provincial gazette and procurement services, not dedicated La Coronada board/archive mirrors, so they are not included in this capture and their omission does not make the municipal board incomplete.

## Live capture and evidence

Live capture was run on 2026-12-06 using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, with `manifest._output_dir` set to `evidence/` and `municipio.anuncios_runner.update`.

- Result: `status=ok`, 11 notices, 1 pagination click, `truncated=false`; state records `complete=true`.
- Page evidence: `evidence/board-page-001.html` (HTTP 200, 38,164 bytes) and `evidence/board-page-002.xml` (HTTP 200, 1,883 bytes). Visited URL/status/size records are in `evidence/source-pages.json`.
- Captured records are in `evidence/anuncios.jsonl`; runner summary and state are in `evidence/capture-runner-result.json` and `evidence/anuncios_state.json`. All 11 new records remain `clase=pendiente` for subsequent classification.
- Published dates present on the board: 2025-01-07, 2026-11-18, 2026-11-30, and 2026-12-02. Every record had a title, publication date, expediente, original procedure, original category, description, and official preview-document URL. No record exposed a separate end date. Categories were 10 `Anuncios` and 1 `Empleo Público`; procedures included `Elecciones` (8), `Selecciones de Personal y Provisiones de Puestos` (1), `Juzgado de Paz` (1), and `Certificados o Informes` (1). Election records confirm non-urbanism subjects are retained.
- The preview-document URL is retained for each notice. The board rows did not expose a separate attachment URL field.

## Planning, licences and schedules

- The [Junta de Extremadura SITEX planning register](https://sitex.juntaex.es/SITEX/planeamiento?municipio=55) is a verified official municipality-specific feed, so `proyectos.enabled=true`. Its public result list currently contains 10 instruments: 6 marked `Vigente`, 2 `En trámite`, and 2 `No vigente`. Seven list an explicit approval-publication date (range 1982-11-16 to 2019-12-10); two have no published date in the list and remain undated. The adapter preserves SITEX record IDs, original figure names, status, explicit publication date, details URLs, and official information-print URLs. Results and source-page evidence are saved as `evidence/proyectos.jsonl`, `evidence/sitex-selection.html`, `evidence/sitex-coronada-results.html`, and `evidence/sitex-capture.json`.
- The Junta e-sede adds a project inventory, not a municipal public-notice mirror. Historic planning documents can also be found in the [Diputación municipal archive](https://www.dip-badajoz.es/cultura/archivo/), including the 1995 subsidiary planning rules.
- `licencias.enabled=false`: no public complete register of issued licences was verified.
- `schedule.enabled=false`: no public official schedule source was verified.
- `geocode.jitter_missing=false`; no coordinates are inferred.

The municipal identity is INE `06039`, province Badajoz, autonomous community Extremadura.
