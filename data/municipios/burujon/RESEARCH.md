# Burujón: research and capture coverage

## Official sources checked

- The [municipal website](https://burujon.es/) labels the front-page list “Tablón de anuncios” and links its entries to the [Ayuntamiento category archive](https://burujon.es/category/ayuntamiento/). The archive exposes numbered pages; the adapter follows each page until no later page is linked. It does not filter by topic or date. Each entry's detail page is read for description, expediente text and attachments when available.
- The homepage links a [Gestiona notice board](https://burujon.sedelectronica.es/board/). The shared Gestiona reader confirmed its explicit empty-board state during capture (zero rows, zero “Mostrar más” clicks), so it is included as a separate official mirror.
- The [transparency portal](https://burujon.es/portal-de-transparencia/) exposes selected files and procurement/transparency materials, rather than a second complete notice-board archive. Its current items overlap notice posts on the municipal board; it is recorded as a useful link, not treated as an independent full-board feed. The separate [Perfil del contratante](https://contrataciondelestado.es/) is an external procurement service and is outside this municipal-board capture.
- The transparency portal links the [older municipal e-sede](https://burujon.toledo.gob.es/). Its host refused the public HTTPS connection during direct access and was also unavailable to the read-only browser. This is a verified availability gap; it could not be enumerated or confirmed as a notice archive. Public notices are still available on the current municipal website and the linked Gestiona board.
- No dedicated municipal notice mirror hosted by the provincial deputation was found. The general [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) is a separate provincial gazette, not a dedicated Burujón issue archive, so it is not included.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to the supplied `evidence/` directory on 2026-12-06. The durable run output is `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Board URL: `https://burujon.es/category/ayuntamiento/`
- Municipal archive pages visited: 4 (3 pagination transitions); Gestiona mirror: 1 empty board page.
- Captured: 36 distinct municipal notices; all 36 have an explicit publication date and source category. Dates run from 2025-06-11 through 2026-10-21. Original categories: 34 `Ayuntamiento`, 2 `Ayuntamiento, PORTAL DE TRANSPARENCIA`.
- Available archive/detail metadata in this run: titles and source URLs on all 36; description and attachment links on 2; publication dates on 36. No source end date, expediente or procedure was exposed in the captured records. The adapter preserves these fields when a source page supplies them and leaves unknown dates empty.
- Coverage is partial: the runner reported `truncated: true` / `complete: false` because detail-page reads failed during the live run, leaving detail metadata unavailable for some records. The four index pages were visited and their 36 entries were retained. The older `burujon.toledo.gob.es` e-sede was also inaccessible as described above. A later successful complete capture is needed before treating this snapshot as complete.

## Other feeds

No reliable public planning-instrument inventory was found. The municipal [Urbanismo page](https://burujon.es/urbanismo/) describes the service but does not publish a verifiable planning register, so `proyectos.enabled` is false with that coverage limitation. Licences and schedules remain disabled; missing-coordinate jitter is false.
