# Anglesola: announcement and planning sources

## Notice sources and scope

The official municipal site links its **Tauler Electrònic** to the Generalitat of
Catalonia's e-TAULER service for institution `2502730008`. The municipal Seu-e
transparency page, under “Tauler d'edictes i anuncis”, links to the same board.
The capture therefore uses the e-TAULER public list and its public detail,
evidence, and document-information endpoints. It requests state `0` (active and
historic) with no text, category, or date filters, then follows every API page.

- [Municipal Tauler Electrònic link](https://www.anglesola.cat/tramits/tauler-electronic)
- [Anglesola e-TAULER board](https://tauler.seu.cat/inici.do?idens=2502730008)
- [Municipal transparency notice-board page](https://seu-e.cat/ca/web/anglesola/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
- [Official e-TAULER institution metadata](https://tauler.seu-e.cat/api/ens/2502730008)

The public board API response reported 289 records. The live capture visited 12
e-TAULER list pages (page indices 0 through 11; 11 pagination advances) and
queried one page in the secondary public seat at
https://anglesola.eadministracio.cat/board/, which explicitly reported no
items. It returned 289
unique notice IDs: 6 tagged `ACTIU`, 282 tagged `HISTORIC`, and one list row
without either tag. All 289 rows have source publication and withdrawal dates,
in ISO format. Source categories were available for 256 rows and provenance
classifications for 287. The source does not expose a distinct procedure field
in these entries; that field is left empty while the original classification
objects, including document type and origin, are retained. Expediente,
published filename, and document references were recovered for 288 rows.

One archived record remains a detail-access gap: notice `181127`, “LICITACIÓ DE
LES OBRES DE PAVIMENTACIÓ DEL CAMÍ DE FERRUGATS D'ANGLESOLA”. The list returns
the title and dates, but its official detail endpoint responds HTTP 403 with
`edicte-retirat`; the attachment, expediente, and file evidence are no longer
publicly visible. The row is retained, and the runner marks this capture
`complete: false` / `truncated: true` rather than claiming full detail coverage.
Its verifiable source URL is
https://tauler.seu-e.cat/detall?idEns=2502730008&idEdicte=181127.

The board listed publication dates from 2018-11-22 through 2026-11-30 and
withdrawal dates from 2018-12-05 through 2026-12-31. The live files
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the
captured notice rows and runner state.

The public [Anglesola eAdministració seat](https://anglesola.eadministracio.cat/board/)
also exposes a Wicket/Gestiona notice list. It displayed “No s'han trobat
elements” in its all-types view; the shared Gestiona reader confirmed the
platform's explicit empty-table state. The adapter queries it as a second
source and unions any notices with e-TAULER records. The BOP de Lleida is a
general provincial gazette and the Catalan public procurement profile is a
separate procurement service; neither is represented as a municipal notice
board here.

## Planning feed

The municipal Seu-e page links “Planejament urbanístic” to the Generalitat's
Registre de Planejament Urbanístic de Catalunya (RPUC), queried by municipal
INE code `25027`. This is kept in the normal `proyectos` output, independently
from announcements. The public RPUC JSON endpoint reported and returned 28
records for the Anglesola query in one page. The source labels 21 entries
Anglesola and includes seven territorial records whose lead municipality is
elsewhere. All 28 query results are retained, with source municipality names,
RPUC codes, titles, instrument, expediente, vigency and documented dates.
Twenty-four have the source `data` date field; none documents `dataPublicacio`.
`evidence/proyectos.jsonl` preserves the live inventory
capture.

- [Anglesola Seu-e urban planning page](https://seu-e.cat/ca/web/anglesola/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic)
- [RPUC Anglesola query](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&municipiSel=25027)
- [RPUC public JSON query](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=25027&idioma=ca&first=0&rpp=100&sortColumn=&sortDirection=desc)

No municipal public licence register was verified. Licences are disabled;
schedule capture is disabled and missing-coordinate jitter is false.
