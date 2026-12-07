# Moià — INE 08138

## Official sources

- [Municipal electronic seat](https://moia.eadministracio.cat/board/) — the live
  `Tauler d'anuncis` identifies itself as `espublico gestiona` and is the
  municipality's official notices board. It is read through the shared
  `municipio.gestiona_board` reader, which uses the session bound “Mostrar més”
  pagination and preserves all categories. `?page=N` is not used.
- [Moià open government and transparency portal](https://seu-e.cat/ca/web/moia)
  links to [urban planning](https://seu-e.cat/ca/web/moia/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic)
  and [urban management](https://seu-e.cat/ca/web/moia/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/gestio-urbanistica-198).
  These are transparency/document pages, not a verified, complete live project
  feed with reliable record dates and identifiers, so `proyectos.enabled` is
  false. No geometry or planning dates are inferred.
- [Aigües de Moià e-TAULER](https://aiguesmoia.cat/tauler-danuncis/) is an
  official board for the municipal water company, a separate publishing body;
  it is not presented as a mirror of the municipality's own board and is outside
  this municipal authority capture.
- General [BOPB](https://bop.diba.cat/) and independent procurement services are
  useful publication/search links, but are not municipal dedicated board feeds.

## Capture

The adapter delegates to the shared Gestiona reader at the explicit board URL.
It captures every visible row regardless of subject/category, including
employment, budget, urbanism, and all other notices, and follows every available
“Mostrar més” page. The shared reader deduplicates by its stable source/document
identity. Dates are emitted only when shown in the board; source categories,
procedure, description, file/expediente, official document preview URL, and
attachment links are retained where exposed by Gestiona.

Live capture: **2026-12-07**. `municipio.anuncios_runner.update` used
`manifest._output_dir = evidence/` and the public URL above. It visited the initial
board page and followed two “Mostrar més” requests (3 page responses total),
returned **53 notices**, and reported `truncated: false` / `complete: true`.
The original categories were `Anuncis` (24), `Pressupost` (5), `Edictes` (9),
`Òrgans de govern` (1), `Ordenances i reglaments` (11), and `Ajudes i
Subvencions` (3). No subject filter was applied. Publication dates explicitly
shown by the board range from **2012-05-31** to **2026-12-04**; no end dates were
provided in the captured rows. The listing provides title, expediente where
present, procedure, original category, description, publication date, stable
Gestiona document UUID, and an official preview-document URL. No separate
attachment links were exposed in the listing response. No archive/history
control or archive link appeared on the public board page; older notices that
remain in its paginated public listing were included.

Evidence files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
All 53 records are marked `clase: pendiente` by the shared pipeline. The state
records `clicks: 2` and `complete: true`.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_moia`: 3 tests passed. Tests cover a non-urbanism
employment notice/category and the shared reader following a second page to
completion. Live capture completed with 53 notices across 3 page responses and
no reported gaps.
