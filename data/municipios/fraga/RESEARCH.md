# Fraga — INE 22112

Verified live on 2026-12-07. The official notice source is the Fraga electronic
office's public Gestiona board. The shared reader was configured at the exact
official board URL and traversed all visible pages without category, subject, or
date filtering.

## Official sources

- [Official Fraga notice board](https://fraga.sedelectronica.es/board/) — HTTP
  200. The page title is “Tablón de anuncios”; it exposes ten rows initially and
  the Wicket “Mostrar más” control. No historical/archive link or archived-list
  control was present on the inspected board page. The board is treated as the
  current public exposure list.
- [Fraga electronic office home](https://fraga.sedelectronica.es/info.0) —
  official home URL and notice-board entry point. The direct home route looped
  redirects during this read, so the public `/board/` route was used directly.
- [Fraga transparency portal, urban-planning section](https://fraga.sedelectronica.es/transparency/2dbea33b-b952-4d25-b907-44d0601062af/)
  — HTTP 200; it identifies a separate “Normalización” document collection.
  This is a thematic transparency document area, not another public notice
  board or a complete notice archive, so it is not unioned into the board
  capture. It may be useful for research into those planning files.
- [Aragón SIUa planning system](https://www.aragon.es/urbanismo/siua) and its
  [Fraga inventory record](https://icearagon.aragon.es/inventarioSIUa/inventarioSIUA.jsp?CMUNIINE=22112&CARPETA=22112_Fraga)
  — official, publicly readable current planning inventory. The Fraga row
  identifies a PGOU, definitive approval session date 1983-05-20, and 55
  registered modifications. Its publication-date links are empty. The inventory
  row does not enumerate those modifications or provide geometry, so the
  separate project snapshot contains only the verified current PGOU instrument;
  geometry remains null and `publication_ready` is false.
- [SIUa public planning archive](https://idearagon.aragon.es/archivoSIUa/) —
  official searchable planning-document archive. The current inventory exposes
  one municipality summary row rather than an enumerated list of Fraga's 55
  modifications. This capture does not substitute provincial BOP/BOA general
  feeds for municipal notices.
- The board titles include references to the [Boletín Oficial de la Provincia
  de Huesca](https://bop.dphuesca.es/boph). The general BOP is a separate
  provincial gazette, not a dedicated Fraga board; it is not crawled as an
  additional notice feed. Where the municipal board carries a Fraga notice that
  refers to a BOP publication, that board entry is included normally.

## Notice capture

Live `municipio.anuncios_runner.update` result: status `ok`, 37 notices, 3
pagination clicks, `truncated: false`. All 37 are emitted as `pendiente` for the
shared classification pipeline. The evidence files are in the supplied
`evidence/` directory: `anuncios.jsonl` and `anuncios_state.json`.

Every row had a title, absolute official preview-document URL, expediente,
procedure, original category, description, and explicit publication date.
Publication dates span 2026-06-24 through 2026-12-04; no rows documented an end
date. Source categories and counts were: Empleo Público 12, Ayudas y
Subvenciones 4, Ordenanzas y reglamentos 3, Anuncios 13, Presupuesto 4, and
Órganos de gobierno 1. The source categories were preserved unchanged.

## Coverage and validation

The reader saw ten rows on the first page and followed the board's three
additional “Mostrar más” requests. The final state reports `complete: true`.
No board pagination cap, loop, failed page, or other official board/archive
mirror was observed. The board page exposed only current notices; no public
historical notice archive was offered there. The transparency collection and
general provincial gazettes remain separate sources, as described above.

`proyectos.enabled` is true because SIUa provides a verifiable Fraga planning
inventory. The separate snapshot in `evidence/proyectos.jsonl` contains the
current PGOU row only; its 55 modifications are a count, not 55 individually
enumerable records in the source row. No coordinate or geometry is inferred.
Licences and schedule are disabled, and missing-coordinate jitter is false.

Validation: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fraga`
passes 3 tests, covering a non-urbanism notice, multi-page board traversal, and
the SIUa PGOU parser. The live notice capture was run with the manifest's
`_output_dir` set to the supplied evidence directory.
