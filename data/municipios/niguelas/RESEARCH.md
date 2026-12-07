# Nigüelas — INE 18143

Verified live on 2026-12-06. The public notice source is the municipal Gestiona
board. The adapter manifest enables the shared `municipio.gestiona_board` reader;
it does not filter by subject or category. New captures stay pending classification.

## Official sources checked

- [Nigüelas municipal electronic notice board](https://niguelas.sedelectronica.es/board/)
  — HTTP 200, accessible read-only. This is the official board linked from the
  Nigüelas sede home navigation. The live listing exposed seven active notices
  across categories `Anuncios` and `Presupuesto`, including electoral, fiscal,
  budget, property and inter-administration matters. It exposed no `Mostrar más`
  control or older-record archive link. The board search form is present, but no
  separate archive/list endpoint was linked from the page. The shared reader
  visited one list page and made zero pagination clicks.
- [Nigüelas sede electronic home](https://niguelas.sedelectronica.es/info.0) —
  search results and navigation identify this as the municipal sede, but a direct
  read on 2026-12-06 redirected in a loop. The board itself remained accessible.
- Municipal website pages [Ordenanzas y Edictos](https://www.niguelas.org/el-ayuntamiento/ordenanzas-y-edictos/),
  [Juntas de Gobierno](https://www.niguelas.org/el-ayuntamiento/juntas-de-gobierno/)
  and [Contratos, Convenios y Subvenciones](https://www.niguelas.org/el-ayuntamiento/contratos-convenios-y-subvenciones/)
  returned HTTP 200 but exposed only page titles and breadcrumbs, without lists,
  documents or archive controls. They do not provide additional extractable
  notices. [Noticias Ayuntamiento](https://www.niguelas.org/category/noticias/noticias-ayuntamiento/)
  is an editorial news archive, not a dedicated official notice-board mirror.
- The sede has a [transparency portal](https://niguelas.sedelectronica.es/transparency)
  and a publicly discoverable transparency category page. Those pages are
  transparency/document navigation, not a second announcement board. No separate
  municipal notice archive was linked or exposed there.
- The [Granada provincial gazette](https://bop.dipgra.es/) is a general BOP, not a
  Nigüelas-dedicated board or issue archive, so it is outside this capture. Some
  active board titles refer to BOP issue publications; their municipal board
  records are included once. The general BOP and independent procurement service
  are useful external references, not omitted municipal-board feeds.
- The Junta de Andalucía's [municipal planning consultation](https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf)
  and individual [BOJA planning publications](https://www.juntadeandalucia.es/boja/2021/239/64)
  are official planning references. They expose statutory planning instruments,
  not a current, reliable inventory of active municipal development projects with
  project records/geometries. The municipality's available urbanism procedure is
  a permit application, not a granted-licence or project feed. Accordingly,
  `proyectos.enabled` and `licencias.enabled` remain false; notice capture remains
  separate.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest output directory set to
`evidence/`. Result: `status=ok`, seven rows, `clicks=0`, `truncated=false`, and
`complete=true`. Evidence is in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`.

All seven records include stable Gestiona IDs, official source/preview URLs,
title, procedure, original category and description. The source explicitly
documents publication dates for all seven: 2026-12-01, 2026-11-27 (two),
2026-11-25, 2026-11-16, 2026-11-05 and 2025-01-20. File/expediente identifiers
are present for all seven. No end dates were shown in the listing. The preview
document URLs are retained as notice links; separate attachment links were not
exposed in the list rows.

The capture covers every row currently exposed by the official active board. It
does not claim historical coverage beyond the board's live list: no public archive
was exposed. The sede home direct redirect loop is recorded, but does not block
the board capture.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_niguelas`
  — 2 tests passed. Tests cover a non-urbanism notice and pagination through a
  second page using deterministic in-memory responses.
- Live `anuncios_runner.update` capture — 7 notices, complete, not truncated.
