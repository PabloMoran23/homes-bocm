# Santa Bàrbara (43138)

## Official notice sources

- The municipal [e-office page](https://www.santabarbara.cat/ca/ciutadania/oficina-virtual/seu-electronica) identifies the “Tauler d’anuncis i edictes” service. The [municipal transparency mirror](https://seu-e.cat/ca/web/santabarbara/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) links to the AOC e-TAULER and describes edicts, notices and other procedures in progress.
- The official board is [AOC e-TAULER for Santa Bàrbara](https://tauler.seu-e.cat/inici?idEns=4313840003). Its public API supports the active and historical notices together (`state=0`) and exposes pagination. Capture includes both rather than just currently active notices.
- Notice detail pages are `https://tauler.seu-e.cat/detall?idEns=4313840003&idEdicte=<id>`. Their public detail and evidence endpoints expose linked document UUIDs and, where supplied, the original expediente and file name. Document links use the AOC public document-info endpoint.
- The municipal [Documentació oficial archive](https://www.santabarbara.cat/ca/ajuntament/govern-municipal/documentacio-oficial) and [public employment pages](https://www.santabarbara.cat/ca/oferta-publica-treball) were also checked. They are subject or document collections, not a second comprehensive notices board; the e-TAULER is the capture source. The municipal [planning page](https://www.santabarbara.cat/ca/ajuntament/planejament-urbanistic) is useful context but does not expose a reliable, complete planning feed suitable for project ingestion.
- The general [Butlletí Oficial de la Província de Tarragona](https://www.dipta.cat/bopt) and the separate public procurement profile are not municipal-dedicated boards, so are outside this capture. Their links may help users locate legally required parallel publications.

## Capture and observed coverage

Live read performed through `municipio.anuncios_runner.update` on 2026-12-07, writing evidence to `evidence/`.

- Board list: 12 pages (pages 0–11, 25 records per page except the final page); 277 distinct notices returned. All pages were read, all 277 detail records and evidence records resolved, and the result was not truncated. State reports `complete: true`.
- Current/archive split: 11 `ACTIU`; 266 `HISTORIC`.
- Publication dates are present for all 277 notices, ranging from `2017-01-19` through `2026-11-23`. End dates are present for 269 notices. No dates are inferred.
- Original AOC classifications and descriptions are available for all 277. They include areas such as `Urbanisme`, `Recursos Humans`, `Recursos Econòmics`, `Ordenances i reglaments`, `Subvencions i ajuts`, environment, population and other topics. The capture preserves all original classifications and states; it does not filter by topic. The list’s category/procedure classification is retained verbatim; procedure is otherwise absent when the source has none.
- The detail evidence metadata supplies an expediente and original file name for all 277 notices. All 277 have a document-info link recorded in `url_adjuntos`.
- The live artifacts are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

No access or pagination gaps were observed. The board is a current plus historical snapshot; it does not establish that the board retains notices older than the earliest returned date. The municipal magazine and general news feed are not official notice boards and are not included.

## Other project feeds

No reliable comprehensive planning feed was verified. The website exposes planning documents and specific project publications, but no complete inventory/feed of planning cases. Therefore `proyectos.enabled: false`. Licences and schedule capture are also disabled; no coordinates are added or jittered.
