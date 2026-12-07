# Santovenia de la Valdoncina — official notices

## Sources reviewed

- [Municipal website](https://www.aytosantoveniadelavaldoncina.es/) links its “Bandos y Avisos” menu to the electronic board. Its prior municipal site archive remains exposed as the paginated [Bandos y Anuncios archive](https://www.aytosantoveniadelavaldoncina.es/ayuntamiento/tablon-de-anuncios/indexOld.html).
- The linked [official eSede notice board](https://aytosantoveniadelavaldoncina.sedelectronica.es/board/) is Gestiona. Capture uses the shared `municipio.gestiona_board.read_board` reader, including the Wicket “Mostrar más” request.
- The municipal site separately lists an entry under [Ofertas de Empleo](https://www.aytosantoveniadelavaldoncina.es/ayuntamiento/empleo/index.html); that linked notice and its detail page are included. Its page does not state a publication date, so the captured date is empty.
- The public old-site route `/ayuntamiento/tablon-de-anuncios/` redirects to the current eSede board. The municipal archive is a distinct older inventory and is included in the union. Other navigation pages reviewed (news, employment, and the procurement profile) are not independent municipal notice boards/gazettes. The provincial BOP and national procurement service are separate feeds and are outside this capture.

## Live capture

Executed `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-06. The raw local runner output is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Current Gestiona board: visited `https://aytosantoveniadelavaldoncina.sedelectronica.es/board/` and made one “Mostrar más” AJAX request; 12 notices, 1 click, no truncation.
- Municipal archive listing: visited `https://www.aytosantoveniadelavaldoncina.es/ayuntamiento/tablon-de-anuncios/indexOld.html` and its linked `?page=2`, `?page=3`, and `?page=4` pages; 31 notices. Each of the 31 linked municipal notice detail pages was also fetched for description and attachment links.
- Employment list: visited the employment index and its one linked notice detail; 1 entry, with a downloadable document. No publication date is stated.
- Combined result: 44 notices (12 current board + 31 archive + 1 employment list), 4 total pagination actions, `truncated=false`, state `complete=true`. All records are retained with `clase: pendiente` by the shared pipeline.
- Dates explicitly published by sources were normalized to ISO format. 43 of 44 records include a publication date: the current eSede notices span 2025-05-22 to 2026-11-20; archived notices span 2012-02-01 to 2020-10-21. The employment entry has no source-published date.
- The Gestiona table supplies title, publication date, expediente, procedure, category, description, and a public preview-document URL for all 12 records. The old archive supplies title/date and linked detail pages; 31 detail pages yielded descriptions and downloadable document links. That archive does not publish an expediente, category, or procedure field, so those remain absent.
- No page or notice detail failed in the verified capture. There are no known pagination caps or loops in this capture.

The similarly named `https://santovenia.sedelectronica.es/` board was not included: it identifies itself only as “Sede Electrónica de Santovenia”, has an empty confirmed notice board, and is not linked from the municipality's official website. The linked municipal seat is the distinct `aytosantoveniadelavaldoncina.sedelectronica.es` domain.

## Planning and other feeds

The municipal archive contains two historical notices about planning/NNUU (2013), but it is a historical announcement archive, not a reliable current planning feed or a full plan inventory. No separate current municipal or official mirror planning register was verified. Therefore `proyectos.enabled=false`; these historical notices are still captured as announcements. `licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false`.
