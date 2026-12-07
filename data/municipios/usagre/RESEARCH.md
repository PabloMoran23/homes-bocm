# Usagre — INE 06136

## Official notices

The municipal notice board is the Usagre electronic office's Gestiona board:
https://usagre.sedelectronica.es/board/ . The municipal website links to the
electronic office at https://usagre.sedelectronica.es/info.1. The board and the
electronic office both expose the same “Tablón de anuncios” route. No additional
dedicated municipal notice-board mirror or public notice archive was found.

The board was read anonymously using the shared `municipio.gestiona_board`
reader. The live capture on 2026-12-06 read the initial listing and followed one
“Mostrar más” request. It returned 11 unique notices and `truncated: false`;
the runner state records `complete: true`. All 11 rows had a source title,
preview-document URL, expediente, description, original category, original
procedure and explicit publication date. No end dates or attachment URLs were
exposed in the board rows. IDs are stable Gestiona IDs derived from the source
host and document UUID. Captured rows remain `clase: pendiente`.

Available categories: Anuncios (3), Ayudas y Subvenciones (3), Ordenanzas y
reglamentos (2), Órganos de gobierno (2), and Empleo Público (1). Procedures
were retained without filtering: Procedimiento Genérico (2), Disposiciones
Normativas (2), Servicios Sociales (2), Elecciones (1), Concesión de
Subvenciones (1), Corporación y Cargos Públicos (1), Órganos Colegiados (1),
and Certificados o Informes (1). All dates were explicit, spanning
2025-01-09 through 2026-11-19. The capture includes non-urbanism entries such
as the employment notice “PAEL USAGRE 2025-2027”, election information, aid
bases and government notices.

The “Archivo” entry reached from the office's procedure catalogue resolves to
“Solicitud de Consulta de Fondos del Archivo”, an application for consulting
municipal archival holdings; it is not an archive of past notice-board entries.
The board exposes no separate historical/archive list. Therefore this capture
covers the complete publicly exposed board listing, not expired notices no
longer served by the board. The general BOP de Badajoz and Diario Oficial de
Extremadura issue archives were not ingested: they are provincial/regional
gazettes, not dedicated Usagre municipal board archives. The independent
contractor profile was also not treated as a notice-board feed.

The municipal website's recent-news section is a news feed, not a separately
identified official notice board. It may republish selected items, but does
not provide a complete notice archive or an additional dedicated board.

## Planning and licences

The municipal transparency page for the urban plan,
https://transparencia.ayuntamientodeusagre.com/urbanismo-obras-publicas-y-medioambiente/plan-urbanistico/,
returned HTTP 403 to a public read on 2026-12-06. The Junta de Extremadura's
SITEX planning register is an official reference and exposes individual
Usagre records, for example:

- https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/35502 —
  NNSS revision 001, modification 001; record states deposit on 2010-06-02 and
  definitive approval publication on 2010-06-16.
- https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/35150 —
  earlier NNSS record marked not in force.
- https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/35022 —
  NNSS modification 002.
- https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/35413 —
  NNSS modification 004/2012.

The official SITEX individual records are useful links, but an exhaustive,
stable municipality-wide project feed was not verified during this research;
therefore `proyectos.enabled` is false pending that verification. No public
licence-grant register was verified, so `licencias.enabled` is false.

## Evidence and validation

Live runner evidence is in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. State: 11 rows, 1 pagination click, complete.
The per-row source document previews are preserved as the original source URLs
in the JSONL. No source requests performed authentication or wrote to an
external service.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_usagre` passes 2 tests. Tests cover a non-urbanism
notice with original metadata and traversal of a second listing page with a
deduplicated union. `anuncios_runner.update` returned status `ok`, rows 11,
clicks 1, truncated false.
