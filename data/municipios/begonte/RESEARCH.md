# Begonte — INE 27007

## Official sources

- [Official Gestiona notice board](https://begonte.sedelectronica.es/board/) — HTTP 200 on 2026-12-06. This is the municipality's official taboleiro and is configured for the shared Gestiona reader. The public listing returned five notices on its first page and no “Mostrar más” control; the reader visited one page (zero AJAX page clicks), found five distinct document UUIDs, and reported `truncated: false` / `complete: true`.
- [Sede home](https://begonte.sedelectronica.es/info.0) — HTTP 200; it links to the same official board. It does not expose a distinct additional notice listing.
- [Municipal website](https://www.concellodebegonte.es/es) — HTTP 200. Its “Actualidade” pages are general municipal news and announcements with their own paginated archive (for example [Galician actualidade archive](https://www.concellodebegonte.es/gl/actualidade/14)). The site also links an “Avisos” page. They are useful supplementary publication pages, but are not a mirror of the full official board: the archive mixes general news and service announcements. No extra records are merged from that general news archive, and it is not treated as an official gazette.
- The [Boletín Oficial da Provincia de Lugo](https://deputacionlugo.gal/) is a general provincial gazette, not a Begonte-specific board or issue archive. Independent provincial publication feeds and procurement services are outside this municipal capture.

## Live capture (2026-12-06)

Ran `municipio.anuncios_runner.update` with the Begonte manifest and `_output_dir` set to the workspace `evidence/` directory. Result: `status=ok`, 5 rows, 0 pagination clicks, not truncated. Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The five source URLs use the official absolute HTTPS preview-document links. Published dates explicitly exposed by the board were 2026-12-03 (three records) and 2026-11-23 (two records). Available source metadata includes title, expediente, original procedure, original category, description, publication date, and document UUID. The board did not expose a separate attachment link in the listing; opening document previews was not needed to capture the listed records. All records remain `clase: pendiente` for downstream classification.

The capture includes environmental ordinance notices, a topographer recruitment notice, and other generic notices. No subject or category filter is applied. The listing currently visible on the public board does not establish a historical archive of removed notices; the municipal site's general news archive does not establish that it is a complete historical board mirror. That archive limitation is recorded here rather than filled with inferred records.

## Planning and other feeds

No reliable, structured municipal planning feed was verified. The official board can carry planning-related announcements and captures them along with every other category, but that is not a planning-project inventory. `proyectos.enabled` is therefore false. No public municipal licence register was verified (`licencias.enabled: false`). Scheduling is disabled and missing geocodes are not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_begonte` — 2 tests passed. Tests cover a non-urbanism notice and following the Gestiona “Mostrar más” page while deduplicating repeated rows.
- Live `anuncios_runner.update` — 5 notices captured successfully; evidence state marks the board complete.
