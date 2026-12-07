# Orce municipal source research

## Official notices

- Primary source: [Orce electronic notice board](https://orce.sedelectronica.es/board/), hosted by the municipality's [official electronic office](https://orce.sedelectronica.es/). This is a Gestiona board; the manifest enables notices and pins the official board URL, and the shared `municipio.gestiona_board.read_board` reader follows its “Más publicaciones” Wicket pagination without subject filters.
- The [municipal website's Ayuntamiento page](https://www.orce.es/ayuntamiento-orce/) links to the electronic office. Its news pages are general municipal news, not an official notice-board mirror.
- The board page exposes a search form and a current notice list. It did not expose a distinct archive or historical-publications page during this review. The live reader returned a complete current-board result; archive publications beyond the exposed board are not claimed as captured.
- A Diputación-hosted URL surfaced as Orce's profile in a public procurement listing, but it is a separate procurement service, not a dedicated mirror of Orce's full municipal notice board. It is outside this capture. The general [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) is also outside scope; it is useful for BOP publications, not a dedicated Orce board archive.

## Live capture

Ran `municipio.anuncios_runner.update` with the loaded Orce manifest and `manifest._output_dir` set to the supplied `evidence/` directory. The capture succeeded on 2026-12-06:

- Board: `https://orce.sedelectronica.es/board/`
- Pages: initial board page only; 0 “Más publicaciones” AJAX clicks.
- Result: 6 notices, 0 duplicates, `truncated=false`, `complete=true`.
- Explicit publication dates range from 2026-10-15 through 2026-12-04. The reader did not infer dates.
- Available fields in this result: stable Gestiona document ID, preview-document URL, title, expediente, procedure, original category, description, publication date. All six source categories were `Anuncios`; procedure and description vary by notice. No end dates or direct attachment links were present in the list rows.
- The six titles are: `146-ORCE` (316/2025), `Acta Tribunal Definitiva` (610/2026), `EDICTO 57/2026` (461/2023), `146-ORCE` (256/2025), `LISTADO CANDIDATOS A JURADO 2027/2028` (572/2026), and `LISTA DE MESAS ELECTORALES POR LOCAL ELECTORAL` (630/2026). Non-urbanism material is retained; no keyword or category filtering is applied.
- Capture evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The official site currently presents only six exposed notices, so the complete flag means the reader exhausted that current board view; it does not represent a historical archive. The current exposed list contains electoral, employment-selection, and general edict material. The board remains authoritative for all subjects, including notices that may be added after this capture.

## Planning and other feeds

Reviewed the official [Orce municipal website](https://www.orce.es/) and the electronic office's urbanism and transparency entry points. No reliable, structured public planning feed or current inventory of named plans/urban projects could be verified. The older-looking [Diputación Orce sede URL](https://sedeorce.dipgra.es/opencms/opencms/sede), referenced by a public procurement record, returned a 404 and was not a usable planning source. Therefore `proyectos.enabled=false`; this does not suppress urbanism notices from the notice-board capture. No granted-licence register was verified, so `licencias.enabled=false`. Schedule capture is disabled and missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_orce` passes. The deterministic test retains a non-urbanism notice and verifies the reader follows a second page and preserves source metadata.
