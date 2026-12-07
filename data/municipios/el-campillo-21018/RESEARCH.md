# El Campillo (21018): notice and planning source research

Research and live capture: 2026-12-06. All source access was public and read-only.

## Notice sources

The official [Gestiona electronic notice board](https://elcampillo.sedelectronica.es/board/) is configured in the manifest and read with `municipio.gestiona_board`. The live capture completed without pagination or reader errors. It visited one board page (`clicks: 0`) and returned eight unique notices. No subject or date filters were applied. The source includes active employment, budget, and ordinance notices as well as four older archive entries (one ordinance and budgets for 2007–2010).

The eight returned publication dates were 2026-11-18 (2 notices), 2026-09-30 (1), 2013-04-30 (1), and 2012-05-03 (4). The reader exposed titles, publication dates, expediente, original procedure and category, description, source document URL, and stable Gestiona document IDs. The live records contain categories including `Empleo Público`, `Anuncios`, `Ordenanzas y reglamentos`, and `Presupuesto`; the employment notice demonstrates that non-urbanism content is retained.

The municipal website also provides a [Publicaciones oficiales search page](https://www.elcampillo.es/es/ayuntamiento/publicaciones-oficiales/) with categories such as bandos, employment offers, regulations, ordinances, procurement, plenary records, budgets, and the notice board. Its form and category controls render, but no publication records or result links are present, including when requesting the “Todos” filter. The site’s exposed [Tablón de Anuncios category page](https://www.elcampillo.es/es/ayuntamiento/publicaciones-oficiales/Tablon-de-Anuncios-00002/) is a 2016 category description that directs readers to the electronic board; it contains no separate announcement archive. These are useful navigation links, but the live notice source is the dedicated Gestiona board.

The separate [Diputación de Huelva provincial bulletin](https://www.diphuelva.es/) and the [State public procurement platform](https://contrataciondelestado.es/) are not municipal dedicated notice-board mirrors; neither is included in this capture. The municipal website links to both institutional information and its own electronic sede. No other dedicated municipal board or gazette mirror was verified.

## Planning and other feeds

The official [P.G.O.U page](https://www.elcampillo.es/es/areas-tematicas/urbanismo/pgou/) is live but says “Actualmente no hay información” and exposes no planning document or record. A [transparency indicator](https://www.elcampillo.es/es/gobierno-abierto/portal-transparencia/resultados-de-transparencia/Esta-publicado-el-Plan-General-de-Ordenacion-Urbana-PGOU-y-los-mapas-y-planos-que-lo-detallan.-00077/) says the PGOU is published, but links to no plan or register. No reliable municipal planning feed could be verified, so `proyectos.enabled` is false. No public register of granted licences was found (`licencias.enabled: false`).

## Capture and limitations

Requested live run: `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. Pages checked were the Gestiona board, the Publicaciones oficiales search page, its Tablón de Anuncios category page, the municipal PGOU page, and the transparency PGOU indicator. The board capture was complete for the visible Gestiona board (8 rows, one page, zero pagination clicks); it was not blocked. Dates are only those explicitly exposed by the source. No dates, coordinates, or missing metadata were inferred. The transparency archive page has an empty rendered result area, so additional items available only through a currently non-rendering search index cannot be ruled out.
