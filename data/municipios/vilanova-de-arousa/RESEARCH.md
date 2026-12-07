# Vilanova de Arousa — INE 36061

## Notice board

Official municipal board: <https://vilanovadearousa.sedelectronica.gal/board/>.
It is the board linked from the official electronic office at
<https://vilanovadearousa.sedelectronica.gal/>. The site identifies itself as
esPublico Gestiona and serves the same Wicket board table and document preview
URLs as Gestiona. The shared `municipio.gestiona_board` reader is configured
directly to this official URL. The adapter is registered in `portal.adapter` as
required by the project.

The live board exposes one listing with four current notices on one page. It has
no next-page, “show more”, archive, or past-notices control in the returned
public page. The home page only repeats three of those entries as recent items.
The listing contains all categories without filtering. Available source fields
are document name, expediente, procedure, original category, description, and
publication date; each item links to its official preview document. The board
does not expose an end date in its listing. The dedicated municipal board is the
capture scope; links to the general Boletín Oficial da Provincia, DOG, and BOE
are separate gazettes, and no separate procurement service was combined.

## Planning source

SIOTUGA, the Xunta de Galicia's official urban-planning register, lists the
municipality's current general instrument as “Normas subsidiarias de
planeamento”, approved 1997-03-14:
<https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES>. The row identifies INE
36061, the instrument and its explicit approval-date field. The adapter emits
that named current instrument as the normal project output; no project geometry,
coordinates, or individual active development expediente is asserted. The
municipal electronic-office navigation also has an “Urbanismo” area but it is a
procedure category, not a public inventory of planning projects.

## Capture and validation

Live HTTP requests on 2026-12-07 returned HTTP 200 for the electronic office,
the board, and SIOTUGA. The board page had four records: publication dates
2026-12-02, 2026-11-26, 2026-10-06, and 2026-01-14. Metadata included original
category “Anuncios”, procedures “Acceso á Información Pública” and
“Modificacións Orzamentarias”, expediente IDs 2754/2026, 11/2026, 2169/2026,
and 41/2026, descriptions, and preview-document URLs. The board's single page
completed without pagination; no record filters were applied. The housing and
other unrelated official gazette feeds were not merged into the municipal
board.

The live `municipio.anuncios_runner.update` capture ran on 2026-12-07 at
2026-12-07T00:10:20Z and returned `status=ok`, 4 rows, 0 clicks, and
`truncated=false` (`complete=true`). The rows were:

- 2026-12-02 — `Informacion_publica_galego_IN627A_2026_001`; expediente
  2754/2026; procedure `Acceso á Información Pública`; description “PROXECTO DE
  DESPRAZAMENTO TUBAXE NOVO CENTRO COMERCIAL”.
- 2026-11-26 — `an.bop.PONTEVEDRA.20261127.2026081356 (1)`; expediente 11/2026;
  procedure `Modificacións Orzamentarias`; description “ANUNCIO APROBACION
  INICIAL MC 32/2026”.
- 2026-10-06 — `Resolución pagamentos`; expediente 2169/2026; procedure
  `Acceso á Información Pública`; description “pago expropiacion LMT-CT A
  GRANXA UFD”.
- 2026-01-14 — `Anuncio - Conservación da Rede Viaria Municipal (2026)`;
  expediente 41/2026; procedure `Acceso á Información Pública`; description
  “Conservación da Rede Viaria Municipal”.

Each has the original category `Anuncios`, an ISO publication date, stable
Gestiona document ID, and absolute preview-document URL. The live SIOTUGA
project extraction returned HTTP 200 and one instrument record, with approval
date 1997-03-14 and no geometry. `evidence/anuncios.jsonl`,
`evidence/anuncios_state.json`, and `evidence/proyectos.jsonl` preserve the
outputs.

Tests use `unittest` and verify all rows on a board page, including a non-
urbanism notice, document metadata/date parsing, stable document identity, and
the SIOTUGA instrument row parser. The board page has no pagination controls or
additional pages, so the live reader completed at zero clicks; there are no
source pages beyond the listing to paginate in its parser test.

Coverage is limited to notices currently exposed by the board. The site offers
no public board archive on the verified page, so expired/removed historical
notices cannot be recovered there. No denial or failed source page was observed.
