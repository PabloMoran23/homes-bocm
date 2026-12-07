# Torrenueva (13085): research and capture

## Official sources

- **Current electronic notice board:** [https://torrenueva.sedelectronica.es/board/](https://torrenueva.sedelectronica.es/board/). The municipal home page links to this electronic seat, and its visible board has the Gestiona `AdvertisementBoardListPanel`; capture uses the shared `municipio.gestiona_board.read_board` reader.
- **Municipal public archive / dedicated mirror:** [https://www.ayuntamientotorrenueva.es/ayuntamiento/administracion-y-gestion/publicaciones-municipales](https://www.ayuntamientotorrenueva.es/ayuntamiento/administracion-y-gestion/publicaciones-municipales). The Ayuntamiento site calls this “Publicaciones Municipales” and links to it as “Ver todos los anuncios.” It exposes a 53-page archive (`?start=2`, etc.); individual articles expose their publication date, body text and attached files. The adapter visits the archive pages and each linked article page and unions them with the current electronic board.
- Useful municipal links: [official Ayuntamiento site](https://www.ayuntamientotorrenueva.es/), [Urbanismo page](https://www.ayuntamientotorrenueva.es/areas-y-servicios/urbanismo), and [Gestiona seat home](https://torrenueva.sedelectronica.es/info.0).

The general [Boletín Oficial de la Provincia de Ciudad Real](https://bop.dipucr.es/) is a separate provincial gazette, not a dedicated Torrenueva board or issue archive, so it is outside this municipal capture. The Diputación's general [municipal e-seat directory](https://sedescr.dipucr.es/) was checked; no dedicated Torrenueva mirror was verified there. Independent procurement feeds are also outside scope.

## Capture and metadata

Live capture ran on **2026-12-06** through `municipio.anuncios_runner.update`, with the manifest output directory set to `evidence/`.

- Gestiona board: 7 notices visible; all 7 had title, ISO publication date, procedure, category (`Anuncios`), expediente and description. The board rows did not expose an end date or direct attachment links; source document preview URLs are retained. The archive pages did not expose an end date either.
- Municipal archive: 53 listing pages visited, containing 106 distinct publication pages. The adapter also fetched all 106 individual publication pages. All 106 had an explicit publication date and description; all carried the source category `Publicaciones Municipales`. Those article pages exposed 119 attachment links across 103 notices.
- Union: 113 records with 113 unique stable IDs. Publication dates range from **2024-01-26** to **2026-12-03**. The official source URL is retained on every record. The original source category and procedure are preserved where exposed; the shared runner marks all records `pendiente` for subsequent classification.
- Runner result: `status=ok`, `rows=113`, `clicks=53`, `truncated=false`; `evidence/anuncios_state.json` reports `complete=true`. The click count is the archive pagination count returned by the adapter; article detail requests are additional page visits.

No failed pages, loops, caps, or access denials occurred in this capture. The current Gestiona board is an active-notice view; the municipal archive is what preserves older public notices no longer shown there. The site did not indicate a distinct historical archive for the Gestiona list itself.

## Planning, licences and other outputs

The Ayuntamiento's [Urbanismo page](https://www.ayuntamientotorrenueva.es/areas-y-servicios/urbanismo) is a collection of project/news posts, not a reliable inventory or feed of planning instruments. No separate verified municipal planning feed was identified, so `proyectos.enabled` is `false`. Licences, schedules and geocoding jitter are disabled as requested; no geometry or dates were inferred.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_torrenueva` passes all 3 tests, including a non-urbanism announcement, two-page pagination, detail metadata and attachment parsing, and partial-result behavior after a failed page.
