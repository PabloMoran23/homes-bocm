# Bellvei municipal sources

## Notice capture

The municipal electronic office links its public notice board from the official
Bellvei municipal site. The board is Gestiona and the shared reader is configured
at `https://bellvei.eadministracio.cat/board/`:

- Official board: https://bellvei.eadministracio.cat/board/
- Official municipal “Exposició pública” page, which links the board:
  https://www.bellvei.cat/ajuntament/exposicio_publica
- Municipal grants information/archive: https://www.bellvei.cat/ajuntament/exposicio_publica/subvencions
- Municipal recruitment page, linked to the public employment transparency archive:
  https://www.bellvei.cat/ajuntament/exposicio_publica/proves_selectives
- Recruitment transparency archive: https://bellvei.eadministracio.cat/transparency/9a53153d-9643-4697-96a1-f8d47c2c8f3d/
- Normativa and resolutions transparency section: https://bellvei.eadministracio.cat/transparency/b877c841-10f1-4a13-b707-f65192db965c/

The official exposition page describes the board as its source for official
notices; the board is not filtered by category or subject. The site also links
the recruitment and normative transparency sections as supplementary public
document archives. They are subject-specific transparency catalogues, not
additional all-subject notice-board lists. The board's own “show more” Wicket
control was followed to the end; the reader reported a complete result. The
separate general BOPT and procurement feeds are not ingested here: the BOPT is a
provincial gazette, and the contractor profile points to Catalonia's separate
procurement platform. Both are useful municipal links but are outside the
municipal-board capture scope.

## Live board capture

Read-only capture performed with `municipio.anuncios_runner.update` using the
project's required shared Gestiona reader and `manifest._output_dir` set to
`evidence/`.

- Board URL: https://bellvei.eadministracio.cat/board/
- Pages visited: 2 (initial board page and one Wicket “show more” response).
- Notices captured: 10; deduplication removed repeated rows between pages.
- State: complete (`truncated: false`), 1 “show more” click.
- Documented publication dates: 2025-06-06 through 2026-12-04. Dates are ISO
  formatted in `evidence/anuncios.jsonl`; no date was inferred.
- Available source metadata is retained: title, publication date, expediente,
  procedure, original category, description, source preview-document URL, and
  Gestiona document UUID. The board does not expose a separate attachment list
  in its rows; each linked preview page can expose the published document.
- Example non-urbanism notice: `DECRET 2026-1718 [Decret de la convocatòria]`,
  dated `2026-12-02`, category `Òrgans de govern`.
- Evidence: `evidence/anuncios_state.json` and `evidence/anuncios.jsonl`.

No access denial or parser/page failure occurred for the live board. Public
transparency archives and the grants page are linked for manual reference; they
are auxiliary archives, rather than a second complete notice board. No claim is
made that the general provincial gazette or separate procurement platform is
part of this municipal-board snapshot.

## Planning and other datasets

The Bellvei transparency portal links urban-planning information to the
Generalitat's Registre de Planejament Urbanístic de Catalunya (RPUC). The
Generalitat describes RPUC as its electronic register of in-force planning
instruments for Catalonia's municipalities and makes a query API available:

- RPUC official information: https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/
- RPUC application: https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/llistatResultats
- Bellvei RPUC query API (municipality filter 43024):
  https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=43024&idioma=ca&firstRecord=0&rpp=100

The adapter reads and paginates this API, retains records whose municipality
field is exactly Bellvei, then reads each record's detail for explicitly
documented approval/publication dates and available document links. The listing
query returned 22 regional results on one page, of which 16 were assigned to
Bellvei; the other municipality results are excluded. The detail pages were
visited for all 16 records. Fourteen records documented approval dates
(`1993-11-10` to `2023-01-25`), 13 documented publication dates (`1994-01-31`
to `2023-05-19`), and the details exposed 391 document links in total. Records
retain the instrument, subject, register expediente, detail URL, these explicit
dates when present, and available document links. This planning inventory is
separate from the announcement capture. No planning geometries are supplied by
these records. The Generalitat route is public and the read-only request
succeeded after using its case-correct application path; no credentials were
required.

No public municipal licence register or published work schedule was verified;
licences and schedule are disabled. Missing-coordinate jitter is disabled.
