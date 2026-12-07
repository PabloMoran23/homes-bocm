# Sorbas (04086)

## Anuncios

Configured source: the current official [Sorbas electronic board](https://sede.sorbas.es/board). It exposes document rows with expediente, procedure, original category, description and publication date. Its “Mostrar más” control uses session-bound Wicket AJAX; the adapter keeps the session cookie and follows each continuation without subject, category or date filters.

The previous official site identifies its board as the board available before **2026-09-21** and links to these dedicated municipal listings hosted on Diputación de Almería:

- [Previous Sorbas board](https://www.sorbas.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad_rol.xsp?p=Sorbas)
- [Sorbas public historical board](https://www.sorbas.es/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=Sorbas)

Both legacy URLs were checked with public read-only requests during the live capture. They returned HTTP 200 with a “Request Rejected / La URL solicitada fue rechazada” response instead of board content. The adapter marks capture state incomplete for this archive gap. The accessible current board was read successfully.

### Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/` on **2026-12-06**. The first `/board` response supplied 10 rows; two session-bound “Mostrar más” pages supplied 10 and 5 rows. Total: **25 document rows**, 2 AJAX clicks, across 3 result batches. `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the capture; the latter records `complete: false` because the legacy board and archive are inaccessible.

The capture retained all listed categories: Urbanismo (9), Anuncios (7), Empleo Público (4), Ordenanzas y reglamentos (3), Órganos de gobierno (1), and Ayudas y Subvenciones (1). Published dates explicitly displayed on the current board range from **2026-10-02** to **2026-12-04**. Each row has a stable Sorbas-scoped ID, absolute document URL, source board URL, title, expediente, procedure, original category, description, publication date where shown, and document link(s). The current rows did not expose a closing date, so none was supplied.

The dedicated municipal board sources above are the capture scope. The general BOP and separate procurement services were not treated as missing board feeds.

## Planning and other feeds

`proyectos.enabled: false`: the authority's prior CMS surfaces planning documents, and the published [2015 Sorbas PGOU approval in BOJA](https://www.juntadeandalucia.es/boja/2015/210/81) is verifiable. The Diputación-backed [PGOU document page](https://www.alcolea.es/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=7414F5EBA3DB4B1FC125832F002AA70A&p=Alcolea) is a static document inventory hosted under Alcolea, not a verified current Sorbas authority feed. No reliable, current municipal planning feed was verified, so it is not presented as an incremental project source.

`licencias.enabled: false` because no reliable public municipal licence register was verified. `schedule.enabled: false`; no verified public municipal schedule feed was found. `geocode.jitter_missing: false`.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sorbas` passes. Tests cover a non-urbanism notice and parsing a second paginated Wicket result.
