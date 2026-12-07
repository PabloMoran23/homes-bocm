# O Carballiño source research

## Notice capture

- Official municipal website: [Citizen services](https://www.carballino.gal/es/ciudadano/) links its “Tablón de anuncios” to the municipal [Gestiona board](https://carballino.sedelectronica.gal/board/). The municipal sede home at [Inicio](https://carballino.sedelectronica.gal/info.0) also presents that same board.
- The board is a Gestiona `AdvertisementBoardListPanel`, with columns for document, expediente, procedure, category, description and publication date. It presents all types by default and exposes a “Máis” Wicket pager. The shared Gestiona reader was used; no subject, category or date filters were added.
- A live `municipio.anuncios_runner.update` capture was written with `manifest._output_dir = evidence/`. On 2026-12-07 it returned `status=ok`, 10 notices, one “Máis” click, and `truncated=false` (`evidence/anuncios.jsonl`, `evidence/anuncios_state.json`). The list-page request exposed 10 rows and the pager response confirmed the end of the current list. Visited: the board page and its one AJAX continuation (2 requests/pages in the reader state).
- Captured publication dates span 2026-02-06 through 2026-12-04. The board provided expediente, procedure, original category, description, publication date, and an official `preview-document` URL per notice. Captured categories included Emprego Público (4), Anuncios (3), Bandos (2), and Ordenanzas e regulamentos (1). The preview page offers “Descargar unha copia”; each notice's official preview URL is retained in the capture as its document link.
- No separate municipal notice archive was exposed by the board. The “Arquivo” item on the sede home resolves to the trámite catalogue, not to an archive of published notices. The board itself is the current public list; no separate historical municipal notice feed was found in the linked official site. The municipal Perfil de contratante uses the [state procurement platform](https://contrataciondelestado.es/), a separate procurement service not included in the board capture. The general [Ourense BOP](https://bop.depourense.es/portal/) is also separate and is not treated as an incomplete municipal board.

## Planning output

- O Carballiño has a reliable official planning feed in the Xunta de Galicia [Rexistro de Ordenación do Territorio e Planeamento Urbanístico](https://territorioeurbanismo.xunta.gal/gl/territorio-e-urbanismo/rexistro-de-ordenacion-do-territorio-e-urbanismo/buscador?provincia=32&concello=625), filtered using the official Ourense and O Carballiño identifiers. This is a dedicated municipal planning register, not the general provincial gazette.
- The live register capture wrote 7 rows to `evidence/proyectos.jsonl`. Metadata includes title, instrument/type, register number, inscription date, approval competence and date, DOGA/BOP publication dates when present, and the linked source archive. Documented planning dates range from 2016-05-28 through 2026-10-07 (inscription dates); the newest entry is PERI AR-15 do PXOM, ROTPG/P/79/2026. No geometry is published in these register rows, so records are not marked publication-ready.

## Coverage limits

- The notice capture covers every row currently exposed by the linked municipal board. It does not include unrelated procurement notices or general provincial gazette issues. No separate public historical notice archive was identified; historic records beyond the board's current list may therefore not be represented.
- Licences and schedule feeds are disabled. The evidence found does not establish a public municipal register of granted licences or a municipal publication schedule.
