# Santa Oliva: source research and coverage

## Official notice board

- Municipal site's **Tauler d'anuncis** links to `https://santaoliva.eadministracio.cat/board/`.
- The AOC `seu-e.cat` transparency page titled **Tauler d'edictes i anuncis** also points to that same official municipal board; it is a directory/mirror page, not another notice feed: `https://seu-e.cat/ca/web/santaoliva/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis`.
- The municipal website's **Avisos** page was also checked: `https://www.santaoliva.cat/ca/ajuntament/informacio-municipal/avisos/`. It is a municipal news/operational notices list (mobility and service updates, among other items), rather than the formal edicts board or a gazette. The site separately labels and links the Gestiona page as **Tauler d'anuncis**. No separate downloadable official-notice archive was exposed there.
- Pages checked for source discovery: `https://www.santaoliva.cat/ca/tramits-i-serveis/`, `https://santaoliva.eadministracio.cat/board/`, the AOC directory page above, and the municipal **Avisos** page above. The live capture visited one board page; it contained all six exposed records and no next-page control.
- The board is an esPublico Gestiona board, so `anuncios.enabled: true` and `anuncios.board_url` use the shared `municipio.gestiona_board` reader. It captures all subjects and retains source title, expediente, procedure, category, description, publication date, and preview-document URL.
- A live read of the official board at capture time yielded **6 notices**, **0 AJAX pagination clicks**, and `truncated: false`. The single exposed page has no “Mostrar más” control. Explicit publication dates: 2026-12-02, 2026-11-30, 2026-11-06, 2026-11-04 and 2026-10-30 (two notices). Metadata fields were populated by the source for all six: title, expediente, procedure, category, description, publication date and official document-preview URL. No end dates or separate attachment listings are shown in the board rows. Full rows and captured state are preserved under the job's `evidence/` directory.
- Examples in the captured board include fiscal notices, a definitive staff-template notice, the municipal post list, a fiscal ordinance and a works/planning notice. All rows are retained without filtering.
- The evidence identifies the visible active board snapshot only. No public archive/history link or separate municipal gazette archive was exposed from the municipal board or its AOC directory at research time. The general [BOPT](https://dipta.cat/bopt) and independent procurement profile are not included as feeds; individual Santa Oliva publications in the BOPT and the contracting profile can be useful source links, but are outside the dedicated municipal board capture scope.

## Planning output

- The official municipal page **Serveis tècnics - Obres** links both the municipal POUM PDF and the Catalan planning registry. The POUM PDF provides a verified normal planning output; the RPUC is the authoritative registry lookup and may contain more detailed plan records: `https://www.santaoliva.cat/ca/tramits-i-serveis/serveis-municipals/serveis-tecnics-obres/`.
- Planning pages checked: the municipal **Serveis tècnics - Obres** page, its POUM PDF link, the linked RPUC search page, and the AOC **Planejament urbanístic** transparency page. The latter is a directory to the RPUC and same POUM document, not another feed.
- POUM document: `https://seu-e.cat/documents/2029193/0/NORMATIVA+POUM.pdf/542ee2bb-049d-4405-9d20-821981aab4b9`.
- RPUC: `https://dtes.gencat.cat/rpucportal/#/consulta/cerca`.
- The adapter emits the named POUM with no invented date or coordinates. It does not claim that this is a full inventory of individual planning cases, and marks geometry/publication readiness unavailable.

## Remaining coverage limits

- Licences and schedule are disabled because no public reliable register of granted licences or municipal schedule source was verified.
- The board's observed live snapshot was non-empty and accessible; it is not blocked. The adapter does not independently harvest the general provincial gazette or contracting service.
