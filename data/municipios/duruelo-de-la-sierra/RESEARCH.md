# Duruelo de la Sierra — INE 42078

Research and live capture: 6–7 December 2026. All reads were public and read-only.

## Municipal notices

- The official municipal page [Tablón de anuncios](https://www.duruelodelasierra.es/tablon-de-anuncios) links to the municipality's [Actualidad archive](https://www.duruelodelasierra.es/actualidad). Its archive form exposes years 2010–2026 and a Drupal pager. The adapter follows every page in each exposed year, without filtering titles or topics. There were no listed items for 2010–2016; the populated archive spans 2017–2026.
- The official [Gestiona board](https://duruelodelasierra.sedelectronica.es/board/) is read through the shared `municipio.gestiona_board.read_board` reader. Its live page exposed five entries and no “Mostrar más”/pagination control. All five preview-document URLs and their source fields were retained.
- The two official lists returned 489 records in total: 484 municipal archive entries and five Gestiona notices. No duplicate title/date pair occurred between the two lists. The web archive exposes 60 year/page URLs across 2010–2026 (plus the initial archive-index read): 2010–2016 one empty page per year; 2017 one page; 2018 nine; 2019 eight; 2020 eight; 2021 six; 2022 five; 2023 five; 2024 four; 2025 four; 2026 three. Captured counts by year in the municipal archive: 2017 6, 2018 90, 2019 75, 2020 74, 2021 53, 2022 43, 2023 42, 2024 40, 2025 40, 2026 21.
- Every captured item has an explicit publication date, from 2017-08-28 through 2026-12-01. The municipal archive listing supplies title, date, and detail-page URL. The five Gestiona rows additionally supply expediente, procedure, original category, description, document UUID, and preview URL. Their source fields are preserved. No editorial classification is applied; the shared capture pipeline marks every row `pendiente`.
- Coverage limit: municipal archive item pages are linked in the captured rows, but their detail-page bodies and individual attachment lists are not fetched. The municipal archive listing itself does not expose those fields. The Gestiona preview-document link is retained as the document URL.
- The municipal tablón landing page has no separate entries of its own. The [Boletín Oficial de la Provincia de Soria](https://bop.dipsoria.es/) is linked by the municipality but is a general provincial gazette, not a dedicated municipal board or municipal-only issue archive, so it is not included. The separate [Perfil de contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink:perfilContratante&ubicacionOrganica=838ASaYs3pU%3D) is likewise outside municipal notice-board capture.

Live `municipio.anuncios_runner.update` result: 489 rows, `truncated: false`, 60 archive page visits counted by the adapter, plus zero Gestiona pagination clicks. Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning and other feeds

The official [Normas Urbanísticas page](https://www.duruelodelasierra.es/normas-urbanisticas) links the municipal Normas Urbanísticas Municipales document in the Junta de Castilla y León's official PlanPublica archive (`cDocId=287324`). The adapter emits this verified planning document as one project inventory record, without asserting an approval date, parcel geometry, or implementation schedule. Its source URL is normalized to HTTPS with the session identifier removed.

No public municipal license register was verified. Licences and schedules remain disabled, and missing-coordinate jitter is disabled. The project record is written to `evidence/proyectos.jsonl` for this capture.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_duruelo_de_la_sierra` passes three deterministic tests, including a non-urbanism notice, multi-page archive traversal, and shared Gestiona/list union.
