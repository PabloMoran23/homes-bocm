# Uruñuela: official notice capture research

## Sources and scope

- Official municipal notice board: <https://urunuela.sedelectronica.es/board/>. This is the municipality's Gestiona board; the shared `municipio.gestiona_board.read_board` reader retrieves its rows and follows the Wicket “Mostrar más” pagination without filtering by subject.
- The municipal website's [Sede electrónica page](https://www.aytourunuela.com/sede-electronica/) links to the electronic office. It is a navigation link to the same board, not a second board or archive. Its landing endpoint `https://urunuela.sedelectronica.es/` returned a redirect loop in the live check, while `/board/` was available.
- The board exposed no separate archive or historical notices link during inspection. Its live table contained one current row and no “Mostrar más” pager, so no additional page was advertised. Only the canonical board URL was read for capture.
- Useful separate sources: [Boletín Oficial de La Rioja](https://web.larioja.org/bor-portada/boranuncio) and the [state procurement platform](https://contrataciondelestado.es/). They are general feeds, not dedicated Uruñuela boards, so they are outside this municipal notice capture. They are not represented as a coverage gap.

## Live capture

Capture was run through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. It succeeded against the public board:

- Board URL: <https://urunuela.sedelectronica.es/board/>
- Pages visited: 1 initial page; 0 pagination clicks.
- Notices returned: 1; `truncated: false` / state `complete: true`.
- Notice: “160-URUÑUELA”; expediente `87/2026`; procedure `Elecciones`; original category `Anuncios`; description “Número de electores nacionales residentes en el municipio 01/10/2026”; published `2026-11-12`.
- Record ID and source document URL are in `evidence/anuncios.jsonl`; capture state is in `evidence/anuncios_state.json`.
- No dates or attachment links absent from the source row were inferred. The record's preview document is the official source URL.

The home page and board had a redirect loop when fetched as ordinary landing pages in this check. The canonical board endpoint itself returned a valid table and no pagination control, so the current capture is not considered blocked or partial. The municipal site's Sede page independently links to the same electronic office.

## Planning and other feeds

The Government of La Rioja describes its [Sistema de Información Urbanística (SIU)](https://www.larioja.org/territorio/es/ordenacion-territorio-urbanismo/siu-sistema-informacion-urbanistica) as a viewer for municipal plans, modifications, and developments, and its [SIU viewer](https://siu.larioja.org/) is an official planning reference. Automated public reads of the authority page, SIU viewer, and IDERioja map service returned HTTP 403 with a Cloudflare challenge. No reliable, parseable Uruñuela planning inventory or feed was verified, so `proyectos.enabled` is false. This is a planning-feed access limitation, not an omission from the announcement capture. The known published Plan General is available as a [BOR notice](https://web.larioja.org/bor-portada/boranuncio?n=638691-1-HTML-286447-X), but that general regional gazette record does not establish a current municipal project feed.

Licences and schedules remain disabled; missing-coordinate jitter is false.
