# Quintanar de la Sierra: source research

## Municipal notices

- Primary source: [official Gestiona notice board](https://quintanardelasierra.sedelectronica.es/board/).
- The board is publicly readable. The live `municipio.anuncios_runner.update` capture on 2026-12-06 fetched the board page once, found no “Mostrar más” control, and returned 5 notices with `truncated=false` and `complete=true`.
- The page exposes title/document, expediente, procedure, original category, description, publication date, and a document preview URL. Its live notices carry publication dates from 2026-02-05 through 2026-12-04. None exposes an end date. Captured original categories are `Anuncios` (3), `Bandos` (1), and `Empleo Público` (1). The capture retains every category and uses the Gestiona reader's stable host/document UUID identifiers; new pipeline classifications remain pending.
- The category selector was opened read-only and showed `Todos` as selected, with `Anuncios`, `Ayudas y Subvenciones`, `Bandos`, `Empleo Público`, `Ordenanzas y reglamentos`, `Órganos de gobierno`, `Presupuesto`, and `Urbanismo` as available values. The shared reader was configured for the all-categories view; no keyword, category, or date filtering was applied.
- The public home route `https://quintanardelasierra.sedelectronica.es/info.0` loops through redirects in the direct client. Its teaser is redundant with the official board; the standalone board is accessible. No archive or historical notices link/control was exposed on the board page or its category selector. A public search result for the official home page surfaced three teaser notices, all within the board's five captured records.
- Useful official municipal site: [Ayuntamiento de Quintanar de la Sierra](https://www.quintanardelasierra.es/inicio), which identifies the e-sede as its notice board.
- `https://altasierradepinares.sedipualba.es/tablondeanuncios/` is the board of the separate Mancomunidad Alta Sierra de Pinares, whose member municipalities include Quintanar de la Sierra. It is not a dedicated Quintanar municipal board and was not merged into this capture. Its general procurement procedure and the general Boletín Oficial de la Provincia are likewise outside the municipal board capture; a BOP-referenced notice already published on the municipal board is retained there.

## Planning output

- Verified source: [Junta de Castilla y León PLAU municipal archive](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=09&municipio=289), linked from the Junta's [monthly municipal planning CSV](https://www.jcyl.es/jcyl/cit/planeamiento_SiuCyL.csv).
- The PLAU page identifies Quintanar de la Sierra and INE code `09289`. Its public listing returned 10 planning records, with source-published dates from 2004-09-06 through 2024-05-06. It explicitly provides publication and approval dates; the adapter preserves both and the source's type code/title. Each record links to the Junta's document file endpoint. No coordinates or geometry are supplied by these records, so none are added.
- The live planning inventory is available through the adapter's normal project backfill/update path. It is not used as a filter for municipal notices.

## Live capture and evidence

- Notice capture: 5 records, 1 board page, 0 pagination clicks, complete according to the reader; source page was the official Gestiona board above.
- Notice dates: 2026-02-05, 2026-02-16, 2026-03-10, 2026-11-18, and 2026-12-04. No end dates were present. Examples include an employment-related vacation plan, a judge-of-peace announcement, a communal bar lease tender notice, a street renaming announcement, and a municipal solar-lot cleaning bylaw notice.
- Planning capture: 10 records from 1 official PLAU page; publication dates 2004-09-06–2024-05-06 and approval dates 2004-07-29–2024-04-25.
- The notice JSONL/state, original board HTML, category-selector response, and planning JSONL are preserved in the supplied `evidence/` directory. No separate municipal archive or additional municipal notice list was discoverable in the reviewed official pages.

## Coverage limits

The municipal notice board was accessible and its exposed all-category list was read to its end, so the live notice capture is not blocked or truncated. The municipal home route currently has a redirect loop, but its standalone notice board works. No historical archive was offered there. The planning archive contains the listed records but supplies no project geometry. No public register of granted licences or municipal publication schedule was verified; licences and schedule are disabled.
