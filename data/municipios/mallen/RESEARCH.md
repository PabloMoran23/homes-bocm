# Mallén — INE 50160

## Official announcement sources

- [Official Gestiona seat](https://mallen.sedelectronica.es/) identifies the
  municipality's electronic seat. Its root URL currently loops through redirects
  for a direct HTTP client; the official dedicated board endpoint is accessible:
  [Tablón de anuncios](https://mallen.sedelectronica.es/board/).
- The board page returned HTTP 200 on 2026-12-06. The shared Gestiona reader
  parsed all 13 listed rows, followed no “Mostrar más” link (none is exposed in
  the returned listing), and reported `truncated: false`. All 13 IDs are unique.
  The page is a single unfiltered municipal listing, and no separate public
  archive link or older-page control was exposed there. No keyword, category, or
  date filtering was applied.
- The 13 records expose publication dates on all rows, spanning
  2024-12-26 through 2026-12-04. Available metadata includes the official
  preview-document URL/UUID, title, expediente, procedure, source category,
  description, and publication date. Categories present: `Anuncios`,
  `Ayudas y Subvenciones`, and `Órganos de gobierno`. All captures are marked
  `clase: pendiente` for downstream classification.
- The municipal [Bandos section](https://mallen.es/servicios/bandos/) is an
  informational service page. The separate [Bandos archive](https://mallen.es/bandos/)
  lists general municipal website posts and activities, not a second official
  exposure board or gazette; neither offers a distinct official notice listing
  to union into the Gestiona board capture. The [municipal news archive](https://mallen.es/municipio/noticias/)
  is likewise general news. These links are useful for context but are not
  represented as statutory board coverage.
- The general [Boletín Oficial de la Provincia de Zaragoza](https://bop.dpz.es/)
  and independent procurement services are not captured as separate feeds.
  They are outside the municipal board scope; the seat's own board includes any
  municipal notices that it has posted from those sources.

## Planning documents

- The municipality's dedicated [PGOU page](https://mallen.es/sede-electronica/pgou/)
  says it publishes the general plan and approved modifications. It returned
  HTTP 200 and links six documents: one PDF titled “Modificación puntual 2”,
  two October 2007 archive parts, two February 2009 archive parts, and one March
  2010 archive. They are preserved as six separate, stable document records in
  the normal `proyectos` output. The page gives no explicit approval or
  publication dates for these linked files; the adapter leaves their dates
  empty. The page does not provide project-specific geometries, so records are
  not marked publication-ready.
- A separate official [ICEARAGON locality data sheet](https://icearagon.aragon.es/fichaDescarga/fichaDescarga_50160000101.html)
  identifies a planning geodata download for Mallén. It is not a feed of
  municipal planning proceedings and is not substituted for individual project
  records or coordinates.

## Local implementation and validation

- Announcement capture uses the shared `municipio.gestiona_board.read_board`
  implementation via `anuncios.enabled: true` and the official `/board/` URL.
- A live `municipio.anuncios_runner.update` run wrote
  `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; result:
  `status: ok`, 13 rows, 0 paging clicks, `truncated: false`, `complete: true`.
  The evidence files contain the captured source fields and stable Gestiona
  document IDs.
- The planning adapter's live check found six official documents and wrote
  `evidence/proyectos.jsonl`.
- `python -m unittest municipio.test_mallen`: 2 tests passed. Tests cover a
  non-urbanism notice, a two-page Gestiona response, retained source metadata,
  empty undocumented dates, and exclusion of external/non-official planning
  links.
- Licences and schedule are disabled. `geocode.jitter_missing` is false.
