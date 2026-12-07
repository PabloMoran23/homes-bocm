# Olocau municipal sources

## Official notices

- Primary board: [Olocau Gestiona notice board](https://olocau.sedelectronica.es/board/).
  The official [sede home](https://olocau.sedelectronica.es/info.0) links to the board and shows a short latest-notices preview. The board's table exposes document, expediente, procedure, original category, description, publication date, and a document preview link. Its search form and Wicket “more results” control are part of the same board. No separate public archive link or older-issues page was exposed on the board during this review.
- The general [municipal website](https://www.olocau.es/v2/) and its public notices/news pages are general communications; they do not expose a second complete official notice list. The latest notices shown on the sede home duplicate items in the board.
- The [BOP de Valencia](https://bop.dival.es/bop/) publishes general provincial gazette issues, including Olocau items. It is not a dedicated Olocau issue archive or municipal board, so it is outside this municipal capture. Independent procurement services are also outside scope.

The adapter uses the shared `municipio.gestiona_board.read_board` reader. It does not filter by subject or category. The live capture on 2026-12-06 read the public board page once, found no active “more results” control, and collected 3 records with `clicks=0`, `truncated=false` (`complete=true`). The sede home was also reviewed; its two-item teaser overlaps the board and is not an independent list. No archive page was linked or exposed, so the current capture covers the public board's currently listed notices, not a historical archive.

Available notice fields in the live capture:

| Title | Publication date | Expediente | Original category | Procedure |
| --- | --- | --- | --- | --- |
| Anuncio aprobación inicial Presupuesto municipal 2027 | 2026-12-04 | 1856/2026 | Anuncios | Elaboración y Aprobación del Presupuesto |
| ANUNCIO REQUERIMIENTO DE DOCUMENTACIÓN | 2026-11-25 | 1796/2023 | Empleo Público | Selecciones de Personal y Provisiones de Puestos |
| ANUNCIO MODIFICACIÓN RPT BOP 11-11-2026 | 2026-11-11 | 452/2025 | Empleo Público | Planificación y Ordenación de Personal |

Each item also has its official `preview-document` URL and source description in `evidence/anuncios.jsonl`. The board did not expose end dates for these rows. There were no gaps, failed pages, caps, or loops in this live read. `evidence/anuncios_state.json` records the successful complete capture. Synthetic two-page Wicket behavior is covered by the adapter test because the current live board has only one page.

## Planning source and output

- Verified planning inventory: [Legislación municipal — Plan General de Ordenación Urbana](https://www.olocau.es/v2/pagina.php?lang=esp&slug=legislacion-municipal).
- The page exposes the PGOU folder, base planning documents, a 25-document “Planos” folder, and Modificaciones Puntuales 1–5. The folder advertises 49 documents: 5 base/correction documents, 25 plan sheets, and 19 documents across the five modifications. The parser groups them into six stable project records and retains all 49 direct PDF links, including titles and the page's displayed file dates as `fecha_listado`.
- Capture fetched the one inventory page and returned 6 records / 49 document links to `evidence/proyectos.jsonl`. The displayed dates are preserved as ISO `fecha_listado` metadata; they are not treated as approval or publication dates. No project phases, coordinates, or geometry are inferred. `publication_ready` is false because the inventory is documentary, without project geometry.
- This official, structured PGOU inventory is why `proyectos.enabled` is true. It documents plan instruments, not every municipal planning expediente or current administrative status.

## Coverage decisions

- `anuncios.enabled: true`; official board URL is `https://olocau.sedelectronica.es/board/`.
- `licencias.enabled: false`: no reliable public granted-licence register was verified.
- `schedule.enabled: false`: no execution schedule with verifiable project coordinates was found in the planning inventory.
- `geocode.jitter_missing: false`; no coordinates are supplied by these sources.
