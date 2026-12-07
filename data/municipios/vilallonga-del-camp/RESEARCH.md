# Vilallonga del Camp — research and capture coverage

## Municipal notices

The active official municipal notice board is the Gestiona board at
<https://vilallongadelcamp.eadministracio.cat/board/>. The electronic site at
<https://vilallongadelcamp.eadministracio.cat/> identifies the provider as
`espublico gestiona`, links this board, and links the old e-TAULER service.
The active board exposes Document, Expedient, Procediment, Categoria,
Descripció, and Data de Publicació. It is read with the shared
`municipio.gestiona_board.read_board` reader.

The former e-TAULER link redirects to the official AOC service at
<https://tauler.seu-e.cat/inici?idEns=4316650006>. Its client shell renders no
server HTML records, but the public read-only API is available. The API
confirms the owner as Ajuntament de Vilallonga del Camp and exposes the
dedicated municipal notices archive at
<https://tauler.seu-e.cat/api/edictes?ens=4316650006&locale=ca>. All records on
the archive response were marked `HISTORIC`; the API reported 20 notices and
2 pages at the service's 10-record page size. Both pages were visited. Detail
records were read for all 20 notices and exposed 40 document/diligence
download-info links. Historical classifications, descriptions, publication
dates, withdrawal dates, titles, and source notice identifiers are retained.

The transparency page for the municipal notice board is
<https://seu-e.cat/ca/web/vilallongadelcamp/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis>.
It describes notices currently in process and points readers to the board; it
does not expose another notice list. The AOC e-TAULER archive is the official
historical mirror linked by the municipal electronic site. No general BOPT
feed or separate procurement service was included.

### Live capture

`municipio.anuncios_runner.update` was run with the loaded manifest's
`_output_dir` set to the supplied `evidence/` directory on 2026-12-06. It
returned `status: ok`, 21 rows, `truncated: false`, and `complete: true`.
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the
capture. There was 1 current Gestiona notice and 20 archived e-TAULER notices.
The documented publication-date range is 2018-12-24 through 2026-12-04; the
archive also documents withdrawal dates from 2019-01-19 through 2020-03-30.
The current example is a fiscal-padron notice dated 2026-12-04, categorized
`Anuncis`, procedure `Padró Fiscal`, expediente `1740/2026`. Archived notices
include employment, planning, public space, public population-register,
economic, and other categories. All captures remain pending classification.

## Planning output

The transparency page identifies the Generalitat's RPUC as the source for
municipal planning rules and links the Vilallonga del Camp POUM. Its public
municipality search API is
<https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=43166&idioma=ca&firstRecord=0&rpp=100&sortDirection=desc>.
The API reported 18 related register entries; 10 name Vilallonga del Camp as
the municipality. The adapter retains those 10 records, their official RPUC
identifiers, source `data` as `data_rpuc` (without assuming it means a
publication date), instrument, topic, expediente, vigencia, explicit approval
and publication dates from the detail API, and 406 linked planning documents.
For example, the POUM record documents approval on 2015-02-27 and publication
on 2015-05-04. The published RPUC `data` values span 1997-04-18 through
2025-03-05. The normal project output is therefore enabled and kept separate
from notices. Geometry is not provided by this capture. No public register of
granted licences was verified, so licences remain disabled; schedule capture
is disabled.

## Gaps and limits

The configured board and the two e-TAULER archive pages returned successfully.
No page cap, loop, failed page, or attachment-detail failure occurred during
the live capture. The old e-TAULER web interface itself is a JavaScript shell;
its public API is the verified alternative used to retrieve and paginate the
archive. The website's general news pages and independent BOPT/procurement
feeds are outside this notice-board capture.
