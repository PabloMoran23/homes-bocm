# Sant Pere de Vilamajor: research and capture

## Official sources

- [Official eAdministració home](https://vilamajor.eadministracio.cat/) links to the [municipal notice board](https://vilamajor.eadministracio.cat/board/). The municipal website also identifies the electronic office as the place for procedures and the notice board: [Seu electrònica](https://www.vilamajor.cat/serveis-i-tramits/que-es-la-seu-electronica?lang=ca).
- The board is an eAdministració/Wicket board on `vilamajor.eadministracio.cat`, not a `sedelectronica.es` board. It shows Document, Expedient, Procediment, Categoria, Descripció, and Data de Publicació. Its “Veure'n més” control appends records through session-bound Wicket AJAX. The adapter follows that control until it disappears; `?page=N` is not used.
- The official municipal [Anuncis / Edictes](https://www.vilamajor.cat/ajuntament/anuncis-edictes) page links back to the eAdministració board and has a distinct “Projectes i memòries en exposició pública” list. The live list contained 25 pages; each page was visited to collect linked public documents. The index reports its last update as 2026-03-18.

## Capture

Live capture was run with `municipio.anuncios_runner.update` and the manifest output directory set to `evidence/`.

- Board: 10 listing responses (initial HTML plus 9 Wicket AJAX pages), 93 notices, 93 linked preview pages visited, and 93 embedded PDF links collected.
- Municipal public-exposure index: 1 index page, 25 listed detail pages visited, and 32 linked attachment URLs collected.
- Deduplicated union: 118 records, 118 unique IDs and notice URLs, 125 attachment URLs. The board and exposure list contained no identical titles in this capture.
- Every board notice documented a publication date. Available dates range from 2023-07-17 through 2026-12-04 (ISO 8601). The 25 public-exposure index entries did not provide publication dates, so their date fields remain absent.
- Original board categories were retained as published: Anuncis (55), Ajudes i Subvencions (17), Pressupost (11), Òrgans de govern (8), and Ordenances i reglaments (2). The 25 public-exposure list entries do not publish a category. The capture includes employment, subsidy, budget, governance, rules, and other board items without subject/date filtering. New records remain pending classification in the shared pipeline.
- `evidence/anuncios_state.json` reports 118 rows and `complete: true`; `evidence/anuncios.jsonl` contains the live rows.

## Coverage limits and adjacent feeds

- No expired-notice or historical archive control was offered on the eAdministració board. The capture therefore covers all records exposed by its current board and pagination, not expired notices no longer exposed there. The municipal public-exposure list is included as a second official source; it is not represented as a complete historic archive.
- The [BOP de Barcelona](https://bop.diba.cat/) is the general provincial gazette, not a dedicated municipal board or issue archive, so it is outside this municipal capture. The municipal [contracting authority profile](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?ambit=5&keyword=sant+pere+de+vilamajor&reqCode=viewDetail&idCap=1088101&) is an independent procurement service and is also outside scope. Both links may be useful for separate research; neither is treated as a gap in the municipal board.
- The municipal public-exposure index is a verified planning inventory and supplies the normal project output separately. Its pages link project documents but publish no reliable dates or geometry; project records leave dates and coordinates empty. No public register of granted licences was verified. Licences and schedule capture are disabled; missing-coordinate jitter is disabled.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_pere_de_vilamajor` passed (4 tests). Tests include a non-urbanism employment notice, date/metadata preservation, Wicket pagination, and the municipal public-exposure index.
