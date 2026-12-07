# Cuevas Bajas (29047): source research and capture

## Municipal notices

The official [Cuevas Bajas Gestiona notice board](https://cuevasbajas.sedelectronica.es/board/) is the primary municipal publication source. Its public `Mostrar más` control is a session-bound Wicket request. The shared `municipio.gestiona_board.read_board` reader follows it and returns every row, without filtering by title, subject, category, or date. The manifest enables this reader and sets the official board URL.

The official [sede information page](https://cuevasbajas.sedelectronica.es/info.0) identifies the municipal notice board and links the Diputación de Málaga transparency portal. The transparency link is a general portal link; no separate Cuevas Bajas notice board or public historical archive link was exposed by the reviewed board or page. The board page exposed one continuation request and then hid `Mostrar más`. The general [Boletín Oficial de la Provincia de Málaga](https://www.bopmalaga.es/) and independent procurement service are useful related publication channels, but are not dedicated municipal-board feeds and are outside this capture.

## Live announcement capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to the absolute `evidence/` directory. The read visited the board listing and made one `Mostrar más` Wicket request (two listing responses total). It returned 10 unique notices; state reports `complete: true`, one click, and 10 rows. `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the capture.

The 10 notices document titles, source preview-document URLs, expediente, procedure, original category, description, and publication date. All 10 have category `Anuncios`; procedures include `Procedimiento Genérico`, `Padrón Municipal de Habitantes`, `Elecciones`, `Alteraciones de Bienes`, `Contrataciones.` and `Modificaciones Presupuestarias`. The capture includes padrón notifications, election records, a water and waste tax-roll notice, an asset notice, a tender-related notice, and a budget modification, confirming it is not limited to urbanism. Explicit publication dates range from 2026-11-19 to 2026-12-03. No end dates or separate attachment URLs were exposed in the board rows. The notices retain their official preview URLs, where source documents are available.

Coverage is complete for the public current board as served on 2026-12-06. No public archive was offered on the exposed page, so the capture does not claim historical notices removed from the current board.

## Planning output

The official Junta de Andalucía [DAEPu resolutions register](https://www.juntadeandalucia.es/medioambiente/daepu/) contains two published records for the Cuevas Bajas PGOU expediente `EA/MA/36/21`, captured as normal project output:

- [Resolution 46063](https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/46063), an environmental scope document dated 2024-10-08. Its official document is [available here](https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/downloadFile/013aa058-904f-11ef-a264-3770333d91f2).
- [Resolution 47500](https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/47500), an environmental scope document dated 2025-01-23. Its official document is [available here](https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/downloadFile/a3e8f666-e551-11ef-ac5d-f5e506365f5a).

This verifies an official planning feed for those PGOU decisions; it is not a complete inventory of all municipal planning instruments, notices, or applications. No coordinates or geometry are published in these records. Licences and schedules remain disabled, and missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cuevas_bajas` passes. Tests cover extraction of the official DAEPu record and attachment URL, plus a non-urbanism notice across multiple Gestiona pages.
