# Palau-saverdera — INE 17120

Verified live on 2026-12-06. The municipality's official e-Tauler is hosted by
the AOC (a dedicated municipal board, rather than the general provincial
gazette). The adapter reads the public paginated JSON service used by that
board, with no subject, category, or date filtering. Planning is disabled as a
separate project feed because no reliable feed of urban-planning projects was
verified. Urbanism notices published to the board are included in the notice
capture. Licences and schedule remain disabled; missing-coordinate jitter is
disabled.

## Official sources

- https://seu-e.cat/ca/web/palau-saverdera — municipal electronic office. Its
  official “Tauler d'edictes” link points to the dedicated municipal board.
- https://seu-e.cat/ca/web/palau-saverdera/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis
  — transparency page for the official electronic notice board; HTTP 200. It
  links to the AOC e-Tauler.
- https://tauler.seu.cat/inici.do?idens=1712080001 — official board entry URL;
  redirects to `https://tauler.seu-e.cat/inici?idEns=1712080001`. The web app is
  a public React shell; its public API is
  `https://tauler.seu-e.cat/api/edictes` with the municipality ID, page, size,
  sort, and Catalan locale parameters. The API identifies the entity as
  “Ajuntament de Palau-saverdera” and reports `amagarHistoric: false`.
- Useful municipal background: https://www.palau-saverdera.cat/urbanisme/
  (no separate reliable project feed verified).

## Capture results and limits

The live `municipio.anuncios_runner.update` capture wrote to the supplied local
evidence directory. It returned `status: ok`, 1,079 notices, `clicks: 43`, and
`complete: true`; 44 list pages were visited (the endpoint caps effective page
size at 25). IDs are stable hashes of the AOC entity and edict identifier.
Published category and procedure classifications, source title, description,
publication and withdrawal dates, source document ID, and detail URL are kept
when supplied. The capture has publication dates for 1,079 notices and end
dates for 1,078; documented date values span 2018-11-15 through 2027-02-03.
No dates are inferred. Rows include all categories, including employment,
urbanism, economic resources, governance, and other notices.

The list API does not expose attachment URLs, so `adjuntos` is empty; notices
remain linked to their official detail pages, where the board exposes the
documents. No other dedicated official municipal archive was found. The
general BOP Girona and independent procurement service are not part of this
municipal board capture.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_palau_saverdera` — 2 tests passed, including a non-urbanism notice and multi-page union behavior.
- Live local capture: `evidence/anuncios.jsonl` (1,079 records) and
  `evidence/anuncios_state.json` (`complete: true`).
