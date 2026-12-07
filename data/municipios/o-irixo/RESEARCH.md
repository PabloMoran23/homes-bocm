# O Irixo — INE 32035

## Official sources and scope

- [Municipal website](https://irixo.gal/) links its electronic office directly. The official sede identifies itself as the Sede Electrónica de O Irixo.
- [Official Gestiona notice board](https://oirixo.sedelectronica.es/board/) is the municipality's `Taboleiro de anuncios`. It exposes the current notices and linked preview documents. This is the capture source; it includes every listed category without filtering.
- [Sede home](https://oirixo.sedelectronica.es/info.0) is useful for checking the sede's public service navigation. It lists an `Arquivo` service under general administration, but no link from the notice board or public navigation verified it as a historical notice-board archive. The sede home URL redirected repeatedly during the direct check, while the official board itself was accessible.
- [Municipal Urbanismo page](https://irixo.gal/gl/urbanismo/) gives the office's opening hours and links to general services; it exposes no planning instruments, project records, or planning feed. `proyectos.enabled: false` is therefore intentional. There is no verified planning output to preserve.
- The municipal [Ordenanzas page](https://irixo.gal/ordenanzas-2/) lists municipal ordinances and is useful for policy context. It does not expose a notice-board archive or project feed. No dedicated municipal board mirror hosted by the Deputación or another public authority was found in the municipal navigation checked.
- The board's procurement navigation points to the general [State procurement platform](https://contrataciondelestado.es/wps/portal/plataforma). That is a separate procurement service, not a dedicated municipal board. The general [Boletín Oficial da Provincia de Ourense](https://www.depourense.es/) is also outside this municipal capture; neither is reported as a missing municipal board feed.

## Live capture — 2026-12-06

Captured through `municipio.anuncios_runner.update` with `manifest._output_dir` set to the absolute workspace `evidence/` directory. The shared Gestiona reader made one request to the official board and followed zero `Mostrar máis` AJAX pages. It returned 7 unique rows, `truncated: false`, and `complete: true`. Evidence files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The seven currently exposed notices have publication dates from `2025-05-05` through `2026-12-01`. The source supplies a title, an absolute preview-document URL, publication date, category, procedure, description, and expediente on these rows. The capture preserves all supplied fields, original categories and procedures, and source URLs; records remain `clase: pendiente` for later classification. Categories in this snapshot: 4 `Axudas e Subvencións`, 1 `Anuncios`, 1 `Ordenanzas e regulamentos`, and 1 `Emprego Público`. A non-urbanism example is `SOLICITUDE PARTICIPACIÓN CAMPAMENTO DE NADAL 2026` (published `2026-11-27`, category `Anuncios`, procedure `Actividades ou Cursos`, expediente `463/2026`).

This is a complete read of the currently exposed live board, not a complete historical archive. No historic board archive was verified in the official public links checked, so expired notices outside the live board are not covered. The separate provincial gazette is not joined to this board result.

## Other coverage

- `licencias.enabled: false`: no reliable public granted-licence register was verified.
- `schedule.enabled: false` and `geocode.jitter_missing: false`.
- Exact authority metadata: INE `32035`, province `Ourense`, autonomous community `galicia`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_o_irixo` — parser/reader tests pass, including a non-urbanism notice and a multi-page fixture with deduplication.
- Live `anuncios_runner.update` — `status: ok`, 7 rows, 0 AJAX clicks, `truncated: false`.
