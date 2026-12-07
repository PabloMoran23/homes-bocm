# Almorox source research

## Notice capture

Primary source: the Ayuntamiento de Almorox's official Gestiona notice board,
[https://almorox.sedelectronica.es/board/](https://almorox.sedelectronica.es/board/).
The official [sede home page](https://almorox.sedelectronica.es/info.0) links to
this same board. The board exposes a `Mostrando: Todos` view and a single list;
its live HTML had no `Mostrar más`, next-page, or archive link. The shared
`municipio.gestiona_board.read_board` reader completed the live read with 0
additional clicks and `truncated=false`.

The live capture on 2026-12-06 UTC returned 15 unique notice documents, all
with an explicit publication date. Dates range from 2011-06-15 through
2026-12-04. Original categories and procedures were retained:

| Original category | Count |
| --- | ---: |
| Anuncios | 7 |
| Bandos | 3 |
| Empleo Público | 3 |
| Urbanismo | 1 |
| Ordenanzas y reglamentos | 1 |

Original procedure counts: Selecciones de Personal y Provisiones de Puestos (3),
Contrataciones (2), Autorizaciones (2), Padrón Fiscal (2), Expropiaciones
Forzosas (1), Otros (1), Colaboración y Delegación de la Gestión Recaudatoria
(1), Calendario Fiscal (1), Procedimiento Genérico (1), and TABLÓN DE ANUNCIOS
(1). The reader retained the official preview-document URL, source document ID,
title, publication date, expediente, category, procedure, and description for
each row. Some descriptions include external reference URLs. The board rows did
not expose separate attachment links. The shared pipeline marked all new rows
`pendiente` for later classification.

Evidence saved from the public sources and runner:

- `evidence/board-first-page.html` — board response HTML.
- `evidence/transparency-index.html` — transparency index response HTML.
- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` — live reader
  output and state (`rows: 15`, `clicks: 0`, `complete: true`).

## Other official lists checked

- [Official transparency portal](https://almorox.sedelectronica.es/transparency):
  its `7. URBANISMO, OBRAS PÚBLICAS Y MEDIO AMBIENTE` entry reports 0 items.
  It does not expose a planning document inventory to use as a project feed.
- The Gestiona board itself includes notices across employment, urbanism,
  ordinances, fiscal matters, general announcements, and bandos. No separate
  public archive/list was linked from its live page; the old 2011 ordinance
  entry is present in the same `Todos` list.
- The municipal [sede home](https://almorox.sedelectronica.es/info.0) surfaces
  current board notices as well as linking to the board. It is not a separate
  notice source and is not polled separately.

The Diputación's [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/webEbop/)
is a general provincial gazette, not a dedicated Almorox issue archive or
municipal board mirror, so it is outside this municipal capture. The municipal
board does include its own `Anuncio_2025-6324 BOP` posting. A separate
Contratación del Estado record is linked from a municipal cleaning tender
notice; the municipal board posting is captured, while the independent
procurement service is not treated as an additional board source.

## Planning, licences, and partial coverage

No reliable official municipal planning feed was verified. The transparency
portal's dedicated urbanism category reports zero items, and the municipal
Gestiona board is an announcement board rather than a complete planning
inventory. Accordingly, `proyectos.enabled` is false and no standard project
output is produced. `licencias.enabled` is false because no public reliable
licence register was verified. These are explicit coverage limits, not empty
successful inventories. The notice capture itself completed successfully; no
notice-board pages or records were reported missing by the reader.

The live official notice board and transparency pages responded successfully
over HTTPS. The configured capture uses the shared Gestiona reader and does no
filtering by subject, category, or date.
