# A Pontenova — INE 27048

## Official sources

- [Municipal electronic sede](https://concellodapontenova.sedelectronica.es/info.0) is identified by the FEGAMP municipal directory and linked by municipal notices. The home route currently redirects in a loop from this read environment.
- [Official Gestiona notice board](https://concellodapontenova.sedelectronica.es/board/) returned HTTP 200 on 2026-12-06. It is the dedicated municipal board, with a “Máis” button that loads subsequent results over Wicket AJAX.
- [Official municipal website](https://concellodapontenova.org/) returned HTTP 200. Its exposed homepage did not establish a second complete notice register, so it is documented as a useful link and not merged as another feed.
- The municipal [Edictos](https://concellodapontenova.org/edictos/) page says edicts are to be incorporated in the electronic notice board and contains no separate listings. Its [employment](https://concellodapontenova.org/oferta-emprego/) page exposes one older 2019 entry, while current hiring notices are on the official board; it is a useful departmental page, not another complete notice register. The [Normativa Municipal](https://concellodapontenova.org/normativa-municipal/) section links to ordinances, regulations and fees but those pages expose no separate current notice list.
- The municipal [Urbanismo](https://concellodapontenova.org/urbanismo/) page links to the [Plan Xeral de Ordenación Urbana](https://concellodapontenova.org/plan-xeral-de-ordenacion-urbana/) and [Proxecto Urbano](https://concellodapontenova.org/proxecto-urbano/) pages. The planning page says it will add informative documentation “as soon as possible” and currently provides no documents, dated planning actions or structured project feed. The Proxecto Urbano page is general explanatory text. This is not a reliable project feed.
- The municipal site links a [Perfil do contratante](https://www.contratosdegalicia.gal/consultaPerfil.jsp?lang=gl), a separate procurement service outside the municipal notice-board capture.
- [Deputación de Lugo BOP](https://deputacionlugo.gal/) is a general provincial gazette, not a dedicated A Pontenova municipal board or issue archive. It is therefore outside this capture. Individual municipal board records link out to BOP notices where applicable.
- [FEGAMP municipal directory](https://www.fegamp.gal/concello/pontenova) identifies the municipality's official website and electronic sede.

## Capture coverage

The shared `municipio.gestiona_board.read_board` reader is used with the official board URL in `anuncios.board_url`. It follows the board's AJAX “Máis” pagination and preserves all listed categories without topic or date filters. Each result includes the stable Gestiona document ID, preview URL, title, source category and procedure, expediente, description and explicit publication date where present. The board rows link to a preview-document endpoint; this is the public document link exposed in the listing.

Live read on 2026-12-06: 20 records on the initial page plus 3 “Máis” AJAX page requests (4 page responses visited), 62 unique notices total, `truncated=false`. All 62 rows show an explicit publication date, ranging from 2022-03-14 through 2026-12-01. Every row includes an expediente, description and public preview URL. Original category counts: Emprego Público 42, Anuncios 10, Bandos 9, Órganos de goberno 1. Original procedure counts: Seleccións de Persoal e Provisións de Postos 42, Procedemento Xenérico 14, Servizos Sociais 6. No end dates or attachment links are separately exposed in board rows; the preview-document URL is the document link provided for each notice. The live runner output and JSONL/state files are preserved under the supplied `evidence/` directory (`anuncios.jsonl`: 62 rows; `anuncios_state.json`: complete true, 3 clicks).

The board showed no public archive control, year filter or older-items link during inspection. It includes records as far back as 2022, but the verified completeness claim is limited to every page exposed by the current official board. No separate municipal archive or dedicated Deputación-hosted A Pontenova board was discovered. The general BOP and separate procurement service are outside the requested municipal-board scope.

No reliable municipal planning/project feed was verified, so `proyectos.enabled` is false. `licencias.enabled`, `schedule.enabled` and `geocode.jitter_missing` are false as required. No project or license records are inferred from notices.

## Validation

`python -m unittest municipio.test_a_pontenova` covers a non-urbanism notice's original fields and follows a second page through the same shared reader contract used by the live capture.
