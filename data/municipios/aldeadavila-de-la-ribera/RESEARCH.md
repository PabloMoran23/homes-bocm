# Aldeadávila de la Ribera — INE 37014

Verified live on 2026-12-06. Notice capture uses the municipal Gestiona board and
the Diputación de Salamanca's page dedicated to municipal announcements. The
general BOP and the independent public procurement profile are not included.

## Official announcement sources

- [Municipal electronic seat](https://aldeadaviladelaribera.sedelectronica.es/info.0)
  links to the official [Gestiona notice board](https://aldeadaviladelaribera.sedelectronica.es/board/).
  The shared Gestiona reader opened the board successfully and followed its
  session based “Mostrar más” pager until no further page was exposed. This live
  board displayed two notices and no pager button: 0 pagination clicks, 2 rows,
  `truncated: false`. The page exposes title, expediente, procedure, original
  category, description, publication date, and a document preview URL. The two
  current records were published on 2026-11-09 (expediente 358/2026, “Disposiciones
  Normativas”, category “Anuncios”) and 2026-10-22 (expediente 297/2026,
  “Contrataciones.”, category “Anuncios”). No end date is exposed. The board page
  has a search field but did not expose a public archive or older page in this
  capture.
- The Diputación's official municipal profile links to a dedicated [Anuncios del
  municipio list](https://www.lasalina.es/Aplicaciones/GestorInter.jsp?codmun=14&funcion=lstAnuncios&prestacion=anunciosayuntamientos).
  It returned HTTP 200 and explicitly stated “No se dispone de anuncios para este
  municipio”; that confirmed empty list was included in the union as complete.
  The same profile's [urbanism page](https://www.lasalina.es/Aplicaciones/GestorInter.jsp?codMunicipio=14&funcion=VerNormasUrbanisticas&nombre=Aldead%C3%A1vila+de+la+Ribera&prestacion=NormasUrbanisticas)
  links to SiuCyL and states that it has no additional local urbanism information.
- The municipal [town website](https://aldeadavila.es/ayuntamiento/) has an
  Urbanismo section with planning documents, including a provisional modification
  of NUM no. 8. This is a useful document page, but the verified structured
  instrument list comes from SiuCyL below.

The live notice capture was written to `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. It contains two records, both pending later
classification, with source URLs and all available source metadata. The
non-urbanism notice about temporary relocation of municipal offices is retained.
No keywords, category, or date filters are used. The dedicated Diputación mirror
is currently empty. No other dedicated official municipal archive was exposed.
The BOP is a general provincial gazette, so it is outside this municipal capture;
its useful [search page](https://sede.diputaciondesalamanca.gob.es/BOP/) remains
available to researchers. The municipal profile's procurement link leads to a
separate procurement service and is likewise outside scope.

## Separate planning feed

The Diputación urbanism page points to the Junta de Castilla y León's official
[SiuCyL municipal document registry](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=37&municipio=014).
It identifies INE 37014 and returned 15 planning/territorial instrument rows;
the result pager explicitly reports 15 total (requesting offset 15 reports
“16-15 de 15”). Rows include instrument type, title, publication date, agreement
date, and document/list-of-files links where supplied. Publication dates range
from 2001-06-13 to 2020-01-13. Dates are parsed only when explicitly printed.
This is kept as `proyectos.enabled: true`, separate from notices. The source
does not supply verified project geometry or coordinates; none are synthesized.

## Validation and limits

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_aldeadavila_de_la_ribera` — 4 tests passed, including an employment notice, a two-page Gestiona fixture, confirmed empty mirror, and SiuCyL date/document parsing.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to this workspace's `evidence/`: status `ok`, 2 rows, 0 clicks, `truncated: false`.
- Live SiuCyL read: 15 planning records. The registry links to official source documents, but geometry is not available from the index.
- Partial coverage: the Gestiona board exposes the current active listing only; no archive was found in the accessible seat pages. The Diputación mirror confirmed no current announcements. No access denial was observed for either notice source. General BOP publications, unrelated provincial announcements, and separate procurement listings are not pulled into the municipal feed.
