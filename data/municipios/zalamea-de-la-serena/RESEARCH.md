# Zalamea de la Serena — INE 06160

## Official notice sources

- [Municipal notice board](https://zalamea.com/tablon-de-anuncios/) — WordPress archive with notice posts across subjects. The archive was read through its four reachable pages.
- [Municipal bandos archive](https://zalamea.com/bandos-municipales/) — dedicated archive, read through its three reachable pages.
- [Municipal “Información de Interés” archive](https://zalamea.com/category/tablon-de-anuncios/) — additional category archive, included in the union without category or date filters.
- [Zalamea virtual notice board](https://sede.zalameadelaserena.es/portal/noEstatica.do?opc_id=268&pes_cod=-1&ent_id=128&idioma=1) — official town-specific electronic board. It explicitly reports “No se han encontrado expedientes” and “No se han encontrado documentos”; this is a confirmed empty source, not an access failure.

The municipal site links the virtual board from its notice pages. No dedicated municipal board mirror hosted by the provincial authority was exposed by these official pages. The [Perfil del Contratante](https://zalamea.com/perfil-del-contratante/) and a general provincial gazette are useful separate services but are not municipal notice-board archives, so they are outside this capture. Their records are not needed to describe the municipal board’s coverage.

## Live capture

Captured on 2026-12-05 using the requested Python environment and `municipio.anuncios_runner.update`; `manifest._output_dir` pointed to this job’s `evidence/` directory. The adapter returned **408 unique notices**, deduplicated across the three municipal website archives. It visited 417 page URLs (415 unique), including 9 archive-page requests and the confirmed-empty virtual board; article detail pages were also fetched for full descriptions and attachments. The capture state reports `complete: false` because of the partial coverage below.

All 408 records have a documented publication date (range **2018-01-18–2026-12-04**) and description. 396 expose a category; none expose an expediente or procedure field. 194 notices link to attachments, with 353 attachment links total. Dates are normalized to ISO `YYYY-MM-DD`; missing end dates and unsupported fields remain empty. IDs use the stable WordPress post ID with the `zalamea-notice-` namespace. Article URLs, source archive URLs, and attachment URLs are absolute HTTPS links.

### Partial coverage

- The category archive advertises page 2 through `rel="next"`, so pagination is followed. Page 2 returns the same 24 post IDs as page 1 while advancing its `rel="next"` URL; the adapter detects the repeated page, stops that feed, and marks the result truncated rather than treating a loop as a complete archive. Later pages of this feed are therefore not verified as captured.
- One individual notice detail page closed the connection during capture: `https://zalamea.com/anuncioabierto-el-plazo-de-licitacion-expediente-de-contratacion-4-2022-explotacion-yservicio-de-bar-cafeteria-del-hogar-club-de-mayores-del-ayuntamiento-dezalamea-de-la-serena/`. Its archive card was retained; its detail description or attachments may be absent.
- The main notice and bandos archives completed their visible pagination. The official virtual board was accessible and explicitly empty.

Source HTML, the visited URL list, `capture_errors.json`, and runner outputs are preserved under this job’s `evidence/` directory. No authentication or write operation was used.

## Other municipal data coverage

No reliable, complete planning feed was verified. The [Oficina de Urbanismo](https://zalamea.com/oficina-de-urbanismo-zalamea-de-la-serena/) page alone does not establish an inventory of planning instruments or projects. `proyectos.enabled` therefore remains false. Licences and schedule are disabled; missing coordinates are not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_zalamea_de_la_serena` — 3 tests passed. They cover a non-urbanism notice, explicit dates, archive pagination, `rel="next"` pagination, and a live-reader pagination fixture.
- Live runner result: `status: ok`, 408 rows, 416 clicks, `truncated: true`.
