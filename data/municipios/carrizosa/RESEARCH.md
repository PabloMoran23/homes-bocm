# Carrizosa: source research and capture

## Official notice sources

- Current official electronic board: [https://carrizosa.sedelectronica.es/board/](https://carrizosa.sedelectronica.es/board/), linked from the municipality's [electronic administration page](https://carrizosa.es/sede-electronica-2/). This is Gestiona and uses the shared `read_board` reader through `CarrizosaAyuntamientoAdapter`.
- Municipal e-tablón archive: [https://carrizosa.es/etablon/](https://carrizosa.es/etablon/). Its exposed list includes documents of different subjects and years; the adapter retains all linked municipal upload files and follows the two linked notice pages [Juez de Paz](https://carrizosa.es/tablon-de-anuncios-2/) and [Piscina 2022](https://carrizosa.es/piscina-2022/). The archive list is not restricted by keywords, category, or date.
- The [Ciudad Real Diputación Carrizosa sede page](https://sedescr.dipucr.es/carrizosa/) is an official directory/entry point, not a separately exposed Carrizosa notice archive. It failed local TLS certificate verification during inspection. The municipality's own live Gestiona board and its official website archive were readable, so they are captured directly.
- The general [BOP Ciudad Real](https://www.dipucr.es/servicios/bop) and independent procurement/profile feeds are not included. They are separate provincial/service feeds rather than a dedicated Carrizosa board/archive. The municipal e-tablón itself does link municipal copies of selected BOP materials, which are included as ordinary archive records.

## Live capture (2026-12-06)

Executed `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory. Result: `status=ok`, 83 deduplicated records, `truncated=false`, state `complete=true`.

- Gestiona board: one page, zero “Mostrar más” clicks, 2 records. Both explicitly expose category `Anuncios`; procedures `Elecciones` and `Actuaciones Judiciales`; descriptions `CIFRA DE ELECTORES` and `Lista definitiva de candidatos a Jurado`; expediente references `16/2025` and `445/2024`; explicit publication dates `2026-11-11` and `2025-01-10` respectively. The board result had no pagination control.
- Municipal e-tablón: 3 pages visited, 81 records (the index plus the linked Juez de Paz and Piscina 2022 notice pages); no further `next` pagination was exposed; no fetch failures or loops. The individual upload link titles and absolute URLs are exposed, but the list supplies no publication dates, category, procedure, description, or expediente for those links, so these fields are left empty. Dates encoded in upload paths were not treated as publication dates.
- No live records were filtered by subject. All newly captured rows remain pending classification.

Raw HTML evidence is retained in `evidence/gestiona-board.html`, `evidence/municipal-etablon.html`, and the three `evidence/archive-*.html` page snapshots. The runner wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning and licensing coverage

The official site exposes a [Planeamiento General page](https://carrizosa.es/planeamiento-general/) but the verified site navigation does not establish a reliable, current structured planning feed or publication inventory from it. Therefore `proyectos.enabled=false`; no planning projects are asserted. `licencias.enabled=false` because no reliable public licence register was verified. The e-tablón capture remains inclusive and captures any notices about these subjects when published there. Schedule is disabled and missing-coordinate jitter is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_carrizosa` passed (2 tests). Tests cover a non-urbanism notice and following a second archive page.
