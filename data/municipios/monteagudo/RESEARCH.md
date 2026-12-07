# Monteagudo — INE 31173

## Official notice sources

- [Municipal website](https://ayuntamiento.monteagudo.es/) links to the
  [electronic seat](https://monteagudo.sedelectronica.es/info.0). The seat
  identifies its public [notice board](https://monteagudo.sedelectronica.es/board/)
  as “Tablón de anuncios”; this is the configured source. The seat landing page
  also links to [Normativa](https://monteagudo.sedelectronica.es/normative.0),
  which returned no notice rows and does not present an additional notice list.
- The municipal [Trámites page](https://ayuntamiento.monteagudo.es/tramites/)
  links back to the seat for notices and regulations. Its “Trámites y
  licitaciones” link leads to municipal participation/information content, not a
  second notice board. Municipal news and event pages are not presented as an
  official notice register.
- The [public document view](https://monteagudo.sedelectronica.es/preview-document/f6bfccf1-2d14-41ce-bfed-f4aa4d76444d)
  for the captured notice confirms PDF format and exposes “Descargar una copia”.
  The shared Gestiona reader retains the stable preview-document URL; its
  document page's download control is a generated `?x=` endpoint and is not
  included in the shared reader's row contract.
- The general [Boletín Oficial de Navarra](https://bon.navarra.es/) and general
  procurement services are not dedicated Monteagudo board archives, so they
  are outside this municipal capture. No separate official municipal issue
  archive was linked from the board or the municipal notice entry points.

## Live capture

Captured on 2026-12-06 using public, read-only HTTP access and
`municipio.anuncios_runner.update`, with the manifest output directory set to
`evidence/`.

- Board list page visited: 1 —
  https://monteagudo.sedelectronica.es/board/
- “Mostrar más”/Wicket pages followed: 0. No continuation control or archive
  link was present in the returned listing. The shared reader marked the list
  complete (`truncated: false`).
- Notices: 1. The source category was retained as published; no subject filter
  was applied. Original title, procedure, category, description, expediente,
  publication date and source document URL are present in
  `evidence/anuncios.jsonl`.
- Captured notice: “Notificación actos procedimiento ejecutivo nº
  E173000000182026”; category `Anuncios`; procedure `Recaudación en Vía de
  Apremio`; expediente `23/2026`; publication date `2026-12-02`; source URL
  https://monteagudo.sedelectronica.es/preview-document/f6bfccf1-2d14-41ce-bfed-f4aa4d76444d.
- Attachments: the document page identifies the notice as a PDF and offers a
  generated copy-download endpoint. That endpoint is not a stable link exposed
  in the list row or the shared reader contract; the stable preview link is
  retained.

The official municipal site's home, transparency/trámites page and electronic
seat landing page were checked for other official notice entry points. The
electronic seat is the only dedicated public notice list found. A general BON
search result for Monteagudo is not treated as an issue archive dedicated to
this municipality.

## Planning, licences and schedule

The municipal website exposes individual plans and public-information pages,
but research did not verify a reliable, complete feed of municipal planning
projects or proceedings with publication metadata. Therefore
`proyectos.enabled: false`. No public register of granted licences was found;
`licencias.enabled: false`. No public schedule feed was verified;
`schedule.enabled: false`. Missing coordinates are not inferred and
`geocode.jitter_missing: false`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_monteagudo` — 2 tests passed.
- Tests preserve a non-urbanism notice and its source metadata, and verify
  multi-page Wicket traversal and union through the shared reader.
- Live output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`;
  one row, zero additional clicks, complete list.
