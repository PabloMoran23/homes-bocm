# Cogollos de la Vega: municipal source research

Research and live read performed on 2026-12-06 using public, read-only HTTP access.

## Notice capture

- **Official municipal seat and board:** [https://cogollosdelavega.sedelectronica.es/board/](https://cogollosdelavega.sedelectronica.es/board/)
- The municipal [Urbanismo page](https://cogollosdelavega.es/ayuntamiento/areas-del-ayuntamiento/urbanismo/) links to this seat. The seat identifies itself as “Sede Electrónica de Cogollos de la Vega” and exposes the board through its public menu and home page.
- The board is Gestiona. Capture uses the shared `municipio.gestiona_board.read_board` pager; the adapter follows each public preview-document page to retain its official “Descargar una copia” link. IDs are the shared reader's stable, host-and-document-derived IDs.
- **Capture result:** 11 notices; 10 rows in the first response and 1 row after one “Mostrar más” request. `anuncios_state.json` reports `complete: true`, `clicks: 1`, `rows: 11`; no list page failed or repeated. Each notice has a title, official preview URL, publication date, expediente, published category, procedure, description, and PDF link.
- Published dates documented by the source run from **2022-06-28** to **2026-11-20**. Categories preserved as published: Empleo Público (4), Presupuesto (4), Bandos (2), and Anuncios (1). All subjects are retained, including employment, animal notices, subsidy, and budget/account notices.
- Evidence from the live runner is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

### Official archive check

The home page links “Histórico de Transparencia” to [Diputación de Granada's G·TABLÓN](https://moad.dipgra.es/moad/Gtablon_web-moad/). Its public organization selector separately lists “P.T. de Cogollos de la Vega” and “T.A. de Cogollos de la Vega.” I selected the T.A. organization (id 193) and ran its public unfiltered search. The result stated “No hay ningún registro”; it exposed no additional notices or document pages. The P.T. entry is the transparency portal, not an additional notice-board list. No historical archive link or date filter was exposed on the municipal Gestiona board itself.

The general [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) is a useful related source, but it is a province-wide gazette, not a dedicated municipal board or municipal issue archive. It is outside this municipal capture. Independent procurement services are also outside scope; the municipal board's notices are captured regardless of subject.

## Planning and licences

- The official [municipal Urbanismo page](https://cogollosdelavega.es/ayuntamiento/areas-del-ayuntamiento/urbanismo/) contains appointment/contact information, but no current planning-project inventory, official planning feed, or public case list. It links no planning documents.
- The Diputación's publicly available planning material is a static general reference and does not provide a verified, current Cogollos de la Vega project feed. No reliable authority-maintained feed was found, so `proyectos.enabled` is `false`; no ordinary project records are emitted.
- No public register of granted works or activity licences was verified. Application forms are not a register, so `licencias.enabled` is `false`.
- Scheduling is disabled because no public municipal publication schedule was verified. Missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cogollos_de_la_vega` passes both deterministic tests, including a non-urbanism notice and a two-page reader fixture. The live runner `municipio.anuncios_runner.update` returned `status: ok`, 11 rows, 1 click, `truncated: false`.
