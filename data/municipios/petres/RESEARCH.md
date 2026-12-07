# Petrés — INE 46192

## Official sources checked

- [Seu Electrònica de Petrés](https://petres.sedelectronica.es/) — official municipal sede. The homepage exposes the municipal “Tauler d'anuncis” and links its board to [https://petres.sedelectronica.es/board/](https://petres.sedelectronica.es/board/).
- [Municipal notice board](https://petres.sedelectronica.es/board/) — Gestiona board captured through the shared session reader. The response exposes seven current public notices. A direct HTML check found no `more_results`, “Mostrar más”, “Més publicacions”, or archive control in the board response. The reader visited one board page and performed zero AJAX pagination clicks; no separate public archive was exposed from that board.
- [Official Generalitat Valenciana entity listing](https://www.entidadeslocales.gva.es/index.php?Itemid=9&id=46192&lang=es&option=com_reglocal_entloc&task=muestraEntidad&tipo=1) confirms the municipal authority and INE identity.
- The sede also links a [portal de transparència](https://petres.sedelectronica.es/transparency), but it is a separate transparency service and no additional official notice list/archive was verified there.

The municipal sede itself syndicates official notices that cite or publish BOP and DOGV announcements. Those documents remain linked from their municipal board records and are included there. The general [Boletín Oficial de la Provincia de Valencia](https://bop.dival.es/) and independent procurement service are not municipal-board mirrors, so they are not treated as missing board feeds.

## Live capture

Captured 2026-12-06 using `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. Result: `status=ok`, 7 records, 0 AJAX clicks, `truncated=false`, `complete=true`. Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The seven rows include fiscal ordinances and fees, a budget, two public employment notices, and a planning notice. Original source categories and procedures are retained; all rows are pending classification. Explicit publication dates present in the records are 2026-12-04 (3), 2026-12-03 (1), 2026-11-18 (1), 2026-10-08 (1), and 2026-08-14 (1). These come from the board's date fields, not capture time. Each notice has an official preview-document URL and expediente. The list exposes no separate attachment links in its row data.

The board reports current public notices; the captured scope does not claim to include removed/expired notices from a historical archive because none was exposed. No independent reliable planning-project register was verified, so `proyectos.enabled=false`; planning announcements are still captured by the all-category board reader. No licence register was established. Licences and schedule remain disabled; missing-coordinate jitter is disabled.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_petres` — 2 tests passed. Tests preserve a non-urbanism employment notice and exercise two-page Gestiona parsing without network access.
- Live update produced seven records and a complete board state as above.
