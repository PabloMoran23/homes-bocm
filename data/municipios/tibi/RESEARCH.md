# Tibi — municipal notices and planning sources

Research and live capture: 2026-12-06.

## Notice sources

- Official municipal notice board: [https://tibi.sedelectronica.es/board/](https://tibi.sedelectronica.es/board/). This is the Tibi Gestiona public board. The official Ayuntamiento [Sede Electrónica page](https://www.tibi.es/sede-electronica/) identifies it as its Tablón de Anuncios and names the board sections Bandos, Anuncios, Ordenanzas Municipales, Empleo Público, Órganos Municipales, Presupuesto, Urbanismo, and Ayudas y Subvenciones. The board table itself shows original category and procedure fields, so the shared Gestiona reader is configured for the whole board without filters.
- Ayuntamiento [home page](https://www.tibi.es/) and [Urbanismo page](https://www.tibi.es/informacion/urbanismo/) link to the same official board. The Urbanismo page also publishes selected planning documents and dedicated project information; it is not a second comprehensive notice list. Useful links include the [Finca Terol project page](https://www.tibi.es/informacion/proyecto-urbanizacion-finca-terol/) and [Maigmó–Bonaire documentation area](https://tibi.planifica.org/documentacion).
- The Tibi site links notices from the provincial bulletin, but the general [Boletín Oficial de la Provincia de Alicante](https://www.diputacionalicante.es/bop/) is a separate provincial gazette, not a dedicated Tibi issue archive. It is not included as another feed. The separate procurement profile/service is likewise outside municipal board capture; the board itself remains the source for notices shown there.

## Live board capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to this directory. The capture artifacts are `anuncios.jsonl` and `anuncios_state.json`.

- Board URL: https://tibi.sedelectronica.es/board/
- Pages visited: 1 initial board page; 0 “Mostrar más” requests. The rendered page exposed no further-page control or separate public archive link. The board page includes a search form, but no keyword or category filters were used.
- Result: 15 notices, 0 duplicates removed, `truncated: false`, `complete: true`; capture returned `status: ok`.
- Documented publication dates span 2016-02-24 through 2026-12-04. All 15 rows expose publication date, expediente, original category, procedure, title/description, source document ID, and an absolute `https://tibi.sedelectronica.es/preview-document/...` URL. No end dates were present. The board table provides preview-document links; separate attachment links are not exposed in its list rows.
- Categories in the captured rows include Presupuesto, Órganos de gobierno, Anuncios, Ayudas y Subvenciones, Empleo Público, Bandos, Ordenanzas y reglamentos, and Urbanismo. This includes non-urbanism notices (budget, plenary, employment, subsidy, and ordinance records). New records remain `clase: pendiente` for the shared classification pipeline.
- The reader found a functioning public board and completed its exposed listing. No separate historical archive was linked from the board or the Ayuntamiento's Sede Electrónica page. Coverage therefore describes the complete default board listing at capture time; a non-public or separately indexed archive, if one exists outside those official links, is not verified.

## Planning / project output

The official [Urbanismo inventory](https://www.tibi.es/informacion/urbanismo/) links the consolidated current planning documents and active named planning/project matters, including the modified Plan Especial de Protección (PEP) and EATE for the Pantano de Tibi and the Finca Terol and Maigmó–Bonaire urbanization pages. `proyectos.enabled` remains true; a live adapter read found four linked PEP planning documents on this page and emits them with no inferred dates or geometry. This is a document inventory, not a parcel-level spatial feed. No reliable public licence register was identified, so `licencias.enabled: false`; `schedule.enabled: false` and `geocode.jitter_missing: false`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_tibi` — 3 tests passed, including a non-urbanism notice and a two-page reader fixture.
- Live capture: 15 notices; state records 0 clicks and `complete: true`.
