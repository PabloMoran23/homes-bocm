# Madrigal de la Vera: official notices and planning sources

## Municipal notices

- Official municipal electronic notice board (Gestiona): https://madrigaldelavera.sedelectronica.es/board/
- Official seat landing page: https://madrigaldelavera.sedelectronica.es/info.0
- Official municipal website: https://www.madrigaldelavera.es/
- The board is a Gestiona `*.sedelectronica.es` board, so `anuncios.enabled: true` and `anuncios.board_url` use the shared `municipio.gestiona_board` reader. Its rows expose a preview-document URL, title, expediente, procedure, original category, description, and publication date. Expiry date was not exposed in the captured rows.
- Public seat inspection found the Tablón de anuncios link to the configured board and no separate public board list. The “Archivo” route shown in the seat navigation redirects to the electronic identification page; it did not expose a public notices archive. No unauthenticated archive pages were available to add. The board reader records all rows returned by the public board and follows its Wicket “Mostrar más” pagination. The unrelated general provincial gazette and independent procurement service are not part of this municipal board capture.

## Verified planning feed and normal project output

- The municipality’s official Urbanismo index is https://www.madrigaldelavera.es/%C3%A1reas-y-servicios/urbanismo/ . It publishes the Plan General de Ordenación Urbana and documents for the Modificación Puntual 01/2012 and 01/2022. The adapter retains each linked PDF/ZIP as a planning document with its official source URL and section heading.
- The page is an official document index, not a dated current-project register. No date or geometry is inferred; project records have `publication_ready: false` and `geometry_status: unavailable`.
- A live adapter read wrote 10 linked planning documents to `evidence/proyectos.jsonl`; it found the PGOU and the 2012/2022 modification materials.
- Useful complementary official references: SITEX municipal planning lookup https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=40633 ; Boletín Oficial de la Provincia de Cáceres https://bop.dip-caceres.es/ ; Diario Oficial de Extremadura https://doe.juntaex.es/ . BOP and DOE are general gazettes, so they are not merged into the municipality’s board capture.

## Live capture evidence

Executed `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-06. The resulting capture is in `evidence/anuncios.jsonl` and state in `evidence/anuncios_state.json`.

- Feed: https://madrigaldelavera.sedelectronica.es/board/
- Pages visited: 7 total (initial board plus 6 “Mostrar más” requests).
- Result: 69 notices; `truncated: false`; all 69 are retained with `clase: pendiente`.
- Original categories: Anuncios 20, Bandos 19, Ayudas y Subvenciones 16, Empleo Público 11, Urbanismo 2, Órganos de gobierno 1. No category or subject filter was applied.
- Captured publication dates: all 69 rows expose a date; range 2024-01-02 through 2026-12-04. No end dates were exposed.
- Available metadata: all rows contain title, expediente, procedure, category, description, publication date, source URL, and document ID. No page failures, loops, or page caps occurred.
- A non-urbanism notice was included: “Publicidad PROGRAMA ESCALA” (category “Bandos”).

Coverage follows the public board’s currently exposed paginated listing. A separate public historical archive could not be verified; the seat’s “Archivo” route requires identification, so older notices not exposed on the public board may be absent.
