# Castro Caldelas — INE 32023

## Official notice sources

- [Municipal electronic headquarters](https://castrocaldelas.sedelectronica.gal/) is the official sede for Concello de Castro Caldelas. The page identifies the platform as esPublico Gestiona and links to the notice board.
- [Municipal notice board](https://castrocaldelas.sedelectronica.gal/board/) is the dedicated official list captured by the shared `municipio.gestiona_board` reader. It is the only official municipal board/list found in the sede navigation. The board exposes the notice rows directly, including document previews, expediente, procedure, category, description, and publication date. There was no separate archive list or older-page control exposed in the verified board response.
- The sede also links to the [contractor profile](https://castrocaldelas.sedelectronica.gal/) as a separate service. Independent procurement feeds are not part of this municipal board capture. The [Boletín Oficial da Provincia de Ourense](https://bop.depourense.es/portal/) is a general provincial gazette, not a dedicated Castro Caldelas issue archive, so it is not included in the union. Both are useful discovery links for users seeking those separate publications.

## Live capture

Captured 2026-12-06 using `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. The preserved local evidence is `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Feed: `https://castrocaldelas.sedelectronica.gal/board/`
- Pages visited: 1 initial page; 0 “Mostrar más” requests. The live page exposed no next-page control.
- Result: 3 notices; reader reported `truncated: false` and runner state `complete: true`.
- Metadata present on all three: source title, document UUID and preview URL, expediente `60/2026`, procedure `Declaracións Responsables ou Comunicacións`, category `Anuncios`, description, and publication date.
- Explicit publication dates: 2026-11-13 (`NOTIFICACIONES2026-250-202610262421`), 2026-11-12 (`EDICTOS2026-250-202610262428`), and 2026-11-10 (`023-CASTRO CALDELAS`; description `CIFRA DE ELECTORES NOVEMBRO 2026`). No end dates or attachment links were provided as separate board fields.
- This includes non-urbanism material and keeps every row regardless of category. The live capture had no pages after the first page to follow. The reader marks gaps and caps as truncated; no such condition was observed in this run. The list represents currently exposed board notices, not an independently verifiable historic archive.

## Planning and other feeds

The official sede offers general online services and a contractor-profile link, but this research did not verify a reliable public municipal planning/project inventory or a dedicated planning feed. `proyectos.enabled` is therefore false; no project records, coordinates, or dates are inferred. `licencias.enabled`, `schedule.enabled`, and `geocode.jitter_missing` are false. The manifest uses the exact INE code, province, and autonomous community.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_castro_caldelas` passes. Tests cover a non-urbanism notice and a two-page Gestiona response, including explicit date conversion and completion state.
