# Ribesalbes — research and capture notes

## Official announcement sources

- Municipal electronic notice board: <https://ribesalbes.sedelectronica.es/board/>. The board is hosted on the municipality's official Gestiona e-sede. The home page at <https://ribesalbes.sedelectronica.es/info.0> links to “Tablón de anuncios” and previews recent entries from this same board.
- The board's “Mostrar más” control loads subsequent records with the Wicket AJAX session request handled by `municipio.gestiona_board.read_board`; adding `?page=N` is not a substitute for that request. The captured response presented one more page and then hid the control.
- No separate historical/archive control or dedicated municipal mirror/archive was exposed by the checked board and home page. The board exposes the notices currently shown on its electronic notice board. No additional public municipal archive was identified during this check.

The manifest enables announcements and points to the exact official board URL. It uses the shared Gestiona reader, so notices from every published subject/category are retained as pending classification. The general [Boletín Oficial de la Provincia de Castellón](https://bop.dipcas.es/PortalBOP/) is a useful complementary source for mandatory provincial publications, but is a general provincial gazette, not a dedicated Ribesalbes municipal board; it is outside this municipal capture. The [DOGV](https://dogv.gva.es/) also publishes notices such as planning announcements, but it is a separate general gazette, not a dedicated municipal board.

## Live capture

Ran `municipio.anuncios_runner.update` with the loaded manifest's `_output_dir` set to `evidence/` on 2026-12-06. It returned `status: ok`, 16 records, one pagination click, and `truncated: false` (`complete: true`). The two pages visited were the first response from the board URL and its session-bound AJAX “Mostrar más” response. The board had 11 rows on the initial HTML page and five more from the second request. The home page's three recent-notice previews overlap the same board records and do not form another independent list.

Evidence is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. Publication dates explicitly present in the records span 2015-09-09 through 2026-12-04. All 16 records contain a publication date, expediente/document grouping, original category, original procedure, description, and official preview-document URL. No end date was exposed on these 16 rows. The source categories include Anuncios (9), Presupuesto (5), Empleo Público (1), and Ayudas y Subvenciones (1); all remain `clase: pendiente`. This includes non-urbanism announcements such as budget, employment, tax calendar, and subsidy publications. The source's document previews link to the published records; the listing does not separately expose attachment URLs in its row data.

This is a complete read of the currently exposed board listing, not a historical archive. No failure, page cap, or loop occurred. Since the site did not offer a historical archive on the checked pages, no archive feed was available to add.

## Planning and other feeds

No reliable, complete, currently maintained municipal planning-project inventory was verified. The e-sede board remains included in full, so planning announcements on that board are captured along with all other subjects. DOGV notices can supply individual official urban-planning publications, but they are not a municipality-specific project inventory and are outside the dedicated-board scope. The Generalitat's [Registro Autonómico de Instrumentos de Planeamiento Urbanístico](https://mediambient.gva.es/es/web/urbanismo/registro-autonomico-de-instrumentos-de-planeamiento-urbanistico) and its [urban-planning open data](https://dadesobertes.gva.es/es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-clasificacion-urbanistica) are useful references for the official planning context, but no verified Ribesalbes-specific live project feed suitable for the project's normal output was found. Accordingly `proyectos.enabled` is false. No public municipal licence register was verified (`licencias.enabled: false`); schedule capture is disabled.

## Adapter and validation

The portal adapter is `municipio.adapters.ribesalbes:RibesalbesAyuntamientoAdapter`; announcements deliberately use the shared Gestiona reader. The deterministic unit test stubs the two-page source responses and checks pagination, ISO date conversion, original category, and a non-urbanism budget notice.

Validated with:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ribesalbes
Ran 1 test ... OK
```
