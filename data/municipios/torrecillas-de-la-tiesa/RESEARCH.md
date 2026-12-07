# Torrecillas de la Tiesa: notice board research

## Official source and scope

- The municipal [Gestiona electronic office](https://torrecillasdelatiesa.sedelectronica.es/) links to its [Tablón de anuncios](https://torrecillasdelatiesa.sedelectronica.es/board/). The board is reachable without authentication and is read with the shared `municipio.gestiona_board` reader. The municipality's published electronic-office regulation states that legally required notices and edicts are published on the municipal electronic office as well as the physical town-hall board ([BOP Cáceres, 9 February 2011](https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdf?exporturi=%2F2011%2Ffebrero%2F09%2FC__disco_D_boletin_BOP27.pdf#page=19)).
- The board's public listing is the sole verified official electronic municipal notice-board feed. The Sede's “Archivo” menu opens the archive consultation procedure in the service catalog, not a public archive of notices. The live board exposes no archive selector or further page at capture time.
- The [BOP Cáceres](https://bop.dip-caceres.es/bop/) is a general provincial gazette, not a dedicated Torrecillas municipal board or issue archive, so it is outside this municipal capture. Independent procurement/profile services are also outside scope. The town-branded [Bandomóvil information page](https://www.bandomovil.com/torrecillas) is a useful communications link, but is a separate news/notification service and does not present itself as the official electronic notice board or gazette; it is not included in this board capture.

## Live capture

Ran `municipio.anuncios_runner.update` with the loaded manifest's `_output_dir` set to the requested `evidence/` directory. The shared reader opened `https://torrecillasdelatiesa.sedelectronica.es/board/`, visited one listing page, followed zero “Mostrar más” AJAX pages, and returned one notice with `truncated=false`. Runner state reports `complete: true`, one row, zero clicks. The landing page and document preview were also fetched for source verification. Evidence files `sede-home.html`, `board.html`, `notice-preview.html`, `anuncios.jsonl`, and `anuncios_state.json` preserve the pages and output.

The notice metadata exposed by the board was:

- Title `EDICTO`; description `BANDO SOBRE PROHIBICIÓN APARCAMIENTO EN VADOS` (a non-urbanism notice).
- Original category `Bandos`; procedure `Procedimiento Genérico`; expediente `189/2026`.
- Publication date `2026-04-14`; no end date was exposed.
- Official document page: https://torrecillasdelatiesa.sedelectronica.es/preview-document/d880e111-d2e5-4642-a85a-a9c075c67366. Its public preview confirms PDF format and creation time `2026-04-14 10:57:21`; it offers “Descargar una copia” through a session-bound link.

No missing pages, access failures, caps, or loops were observed. Completeness applies to the exposed current electronic notice board; the physical board and non-board municipal channels are not represented by this capture. No reliable public planning feed or licence register was verified, so those outputs remain disabled. No coordinates or dates were inferred.
