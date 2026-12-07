# Marmolejo: official notices and planning coverage

## Municipal notice board

- Official board: <https://marmolejo.sedelectronica.es/board/>
- The board is an EsPublico Gestiona `*.sedelectronica.es` board. It lists records in a table and pages through a session-bound **Mostrar más** Wicket action. The adapter calls the shared `read_board` reader for this pagination and follows each public preview page to retain its exposed PDF link in `adjuntos`.
- The separate landing URL <https://marmolejo.sedelectronica.es/info.0> redirected in a loop during direct read; the official board URL worked directly and was used as the alternate official entry point.
- The board page exposed no archive, expired-notice view, date/category filter, or additional board list. The captured snapshot therefore represents all rows exposed by the current board pagination, not expired notices no longer exposed there. No dedicated Marmolejo board mirror hosted by Diputación was found.
- The official municipal website has a separate curated legal-document repository at <https://marmolejo.es/documentos-de-relevancia-juridica/>. It contains older announcements, ordinances, and plan documents (including NNSS and a 2019 planning correction), but is not presented as a complete, paginated archive of board notices. It is recorded as a useful research source, not merged into the current notice snapshot. The provincial BOP of Jaén is a general gazette, not a dedicated Marmolejo issue archive, so it is outside this municipal capture. Independent procurement feeds are likewise outside scope.

## Live capture evidence

Capture run: 2026-12-07 through `municipio.anuncios_runner.update`, with manifest output directed to `evidence/`.

- Source/list: <https://marmolejo.sedelectronica.es/board/>
- List pages visited: 3 (initial page plus 2 successful “Mostrar más” responses); `clicks: 2`.
- Result: 26 notices; 26 unique stable IDs; `truncated: false` / `complete: true`.
- Original categories: Empleo Público 6, Anuncios 10, Órganos de gobierno 1, Ayudas y Subvenciones 9. All categories were retained without filtering.
- Metadata available on all 26 rows: title, expediente, procedure, original category, description, publication date, public preview URL, and PDF attachment URL. No end dates were populated by the source. Dates run from 2026-05-08 through 2026-12-06 and are emitted as `YYYY-MM-DD`.
- The evidence files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The shared pipeline assigns all captured rows `clase: pendiente`.
- No list page failed, repeated, or hit the reader cap. Attachments were obtained from every preview page. The only observed coverage boundary is that no expired-notice archive was exposed by the board UI.

## Planning and other feeds

- `proyectos.enabled: false`: the municipal legal-document repository is a curated collection of static documents rather than a dated, complete feed of current planning projects or proceedings. The official page verifies the existence of NNSS documents and a 2019 correction, but does not provide a reliable ongoing project feed. No dates or project records have been inferred from that material.
- `licencias.enabled: false`: no complete public register of granted licences was verified; application forms and general procedure pages are not a licence feed.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.
