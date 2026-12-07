# Sentmenat — adapter research

## Official sources

- Current municipal notice board: <https://sentmenat.eadministracio.cat/board/>. The municipal website says this board replaced the AOC e-Tauler on 2022-02-02 and links to it from the official [announcement about the change](https://www.sentmenat.cat/actualitat/noticies/lajuntament-posa-en-funcionament-un-nou-tauler-dedictes-electronics.html). The homepage at <https://sentmenat.eadministracio.cat/> exposes both the current board and an archive link.
- Legacy municipal e-Tauler archive, linked by the seat as “Tauler electrònic (fins el 31/01/2022)”: <https://tauler.seu.cat/inici.do?idens=826710007>. It redirects to the AOC e-Tauler at <https://tauler.seu-e.cat/inici?idEns=826710007>. Its public JSON API provides paginated notices and record details at <https://tauler.seu-e.cat/api/edictes> and <https://tauler.seu-e.cat/api/edictes/341334?ens=826710007&locale=ca>.
- Separate “Expedients en Exposició Pública” directory in the same official seat: <https://sentmenat.eadministracio.cat/transparency/>. The directory uses Wicket pagination and links public detail pages with their document groups and files. It is included as a separate source because these public exposure records are not all individual items in the current board.
- Dedicated planning publication archive for Sentmenat hosted by Diputació de Barcelona’s CIDO: <https://cido.diba.cat/estatuts/7831908/planejament-urbanistic-ajuntament-de-sentmenat>. The municipal planning page also links to the Generalitat’s [RPUC](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/), an official register of planning documents in force. The adapter uses the municipality-specific dated CIDO archive as the operational publication feed.

The seat also links to the general DOGC, BOPB, BOE Edictal Únic, transparency and procurement services. The general gazettes and procurement profile are not captured as separate feeds: they are not dedicated Sentmenat board or issue archives. CIDO’s municipality-specific planning archive is captured separately as planning output.

## Implementation and capture

`portal.adapter` is `municipio.adapters.sentmenat:SentmenatAyuntamientoAdapter`. `anuncios.enabled` is `true`, and `anuncios.board_url` is the official Gestiona URL. The adapter calls the shared `municipio.gestiona_board.read_board` reader for the live board and unions its unfiltered results with the AOC archive API and public exposure directory. IDs include the source and stable document/page identifier. Original categories, procedure, descriptions, expediente values, dates and public file links are retained where exposed. All captured notices stay `pendiente` for subsequent classification.

The required local capture was run with `municipio.anuncios_runner.update` and `manifest._output_dir` set to `evidence/`:

- Gestiona current board: 31 notices across the initial page and 3 “show more” requests. Documented publication dates range from `2024-12-05` to `2026-12-01`. The board exposes title, expediente, procedure, category, description, publication date and public preview URL. Its live list did not expose a distinct end date.
- AOC e-Tauler archive: 381 notices across 16 API pages (15 pagination steps), plus 381 detail responses. Documented publication dates range from `2017-01-18` to `2022-01-25`; the source describes this archive as available through `2022-01-31`. The archive records expose publication and withdrawal dates, title, description, original classification and public document/diligence links when present.
- Public exposure directory: 36 expediente pages across 4 list pages (3 pagination requests), with 200 public attachment links extracted from the pages and their document groups. These pages did not document publication dates. The directory header advertises `217` related items; the per-expediente attachment counts shown in its paginated list sum to `216`. The adapter preserves all 36 exposed pages and marks the combined board result `truncated: true` for this one-item count discrepancy. `evidence/anuncios_state.json` therefore has `complete: false`; no page failure or loop was observed.
- Combined result: 448 notice/exposure records, all with a public source URL. The current board and archive records have explicit publication dates; the exposure-page entries do not, so their date fields remain empty. Dates are normalized as `YYYY-MM-DD`.

The evidence directory contains the seat homepage, initial and paginated Gestiona responses, AOC archive page/detail JSON, transparency directory and pagination responses, and the linked public exposure detail/group pages. It also contains `anuncios.jsonl`, `anuncios_state.json`, and the separately generated planning output.

## Planning output and limits

The CIDO archive produced 13 planning publication records dated from `2018-05-24` through `2026-06-05`. DOGC and BOPB notices about the same planning matter remain separate when the archive lists them as distinct publications. The index supplies publication date, publication status text, bulletin references and linked documents. It does not provide verified project geometry or coordinates; none are inferred. `proyectos.enabled` remains `true` for this verified municipal planning feed. `licencias.enabled` and `schedule.enabled` are `false`; `geocode.jitter_missing` is `false`.

The transparency directory’s `217` versus `216` counter is the only known partial-coverage flag. General provincial gazettes, the general procurement service and unrelated national notification feeds are outside this municipal capture scope.
