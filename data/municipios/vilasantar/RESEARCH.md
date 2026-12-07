# Vilasantar — INE 15090

## Official notices

Primary source: [Taboleiro de anuncios da sede electrónica](https://sede.vilasantar.gal/sxc/gl/informacion/), the dedicated municipal notice board hosted by the Deputación da Coruña's e-sede platform. The municipal homepage links to this same board. The board explicitly states that it shows only the **100 most recent notices** and directs users to its search form to find older notices. That form requires an arbitrary query and/or date bounds; it does not expose a chronological unfiltered archive or a verifiable total. The adapter therefore reads all 100 displayed notices and marks the capture truncated. Historical notices beyond this cap remain a known coverage gap.

The board pagination exposed `index.html?page=1` through `index.html?page=10` (10 notices per page). The live read visited the initial `/sxc/gl/informacion/` listing plus pages 2–10; page 1 is also linked but duplicates the initial listing. Each of the 100 notice detail pages was fetched. The public listing and detail URLs are on the official `sede.vilasantar.gal` host. The site is shared Diputación infrastructure, but the listed records and archived PDF downloads are explicitly the Concello de Vilasantar's own notices.

The capture includes every listed category without filtering: `EMPREGO` 61, `SECRETARIA` 29, `CULTURA` 5, `Administración` 2, `cultura` 2, and `SEGURIDADE` 1. Detail pages expose an expediente identifier for all 100 records; 100 have explicit listing publication dates; 100 link to one or more official attachments (205 attachment links total). Captured publication dates range from **2022-09-29** through **2026-11-25**. Examples include employment (`GALICIA SUMA TALENTO. 1 PEÓN. DECRETO DE NOMEAMENTO`, 2026-06-19) and cultural assistance (`Convocatoria de axudas a Asociacións do ano 2026`, 2026-11-25). IDs are stable SHA-256 prefixes of canonical official detail URLs. No unprovided dates are synthesized.

The board is the only dedicated municipal notice mirror found. The municipal site's general news feed is not an official notices archive. Links to the general BOP, DOG, BOE, and the contractor profile are useful but represent separate feeds/services; they are outside this municipal capture scope. No separate Diputación municipal issue archive was exposed.

## Planning and other feeds

- [Municipal urbanism page](https://vilasantar.gal/urbanismo/) links to the PXOM and associated planning documents, and refers to the plan as being in drafting. [The PXOM page](https://vilasantar.gal/plan-xeral-de-ordenacion-municipal/) labels its content “Aprobación inicial” and is a static plan document collection, not an ongoing project/planning publication feed. The Xunta listing [Plans en tramitación](https://medioambiente.xunta.gal/en-curso) identifies Vilasantar's PXOM under reference 0904/2009, but is a general regional listing, not a verifiable feed of municipal planning acts or updates. Consequently `proyectos.enabled: false`; no plan document is misrepresented as a current project record.
- No reliable public register of granted licences was verified; `licencias.enabled: false`.
- The seat offers a separate “Perfil do contratante” link. It is an independent procurement service, not a dedicated municipal notice-board archive, and was not included.

## Live extraction and validation

Live `municipio.anuncios_runner.update` ran against the configured board URL with `manifest._output_dir` set to this workspace's `evidence/`. Result: `status=ok`, 100 rows, 9 pagination clicks after avoiding the duplicate page-1 request, `truncated=true`, and all rows pending classification. The source's 100-item display cap—not a parser or individual page failure—is the reason for truncation. `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve this local capture; state records `complete=false`.

The adapter follows page links, deduplicates by official detail URL, fetches every detail page, retains official attachment URLs, category, explicit date, and expediente, and reports failed pages/details or the site's archive cap as truncated. `python -m unittest municipio.test_vilasantar` passed (2 tests), covering a non-urbanism employment notice and multi-page traversal with deduplication and attachments. Deterministic parsing and IDs do not depend on crawl time.
