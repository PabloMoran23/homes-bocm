# Torres (Jaén): municipal notice and planning sources

## Notice capture

- Official municipality website: [https://www.aytorres.es/](https://www.aytorres.es/). Its header links to the electronic seat at [https://aytorres.sedelectronica.es/](https://aytorres.sedelectronica.es/).
- Official notice board: [https://aytorres.sedelectronica.es/board/](https://aytorres.sedelectronica.es/board/). The page title identifies it as “Tablón de anuncios”; this is a Gestiona board, so `anuncios.enabled: true` and its official `board_url` are configured in the manifest and the shared Gestiona reader is used.
- Live local capture on 2026-12-06 read 25 notices: one initial listing plus two “Mostrar más” AJAX page requests (`clicks: 2`). The reader returned `truncated: false`; state is complete. There were no archive/history links or archival listing controls exposed on the board page. The listing presents current/exposed notices, not a historic archive.
- Published dates explicitly present in the captured rows range from 2025-09-24 through 2026-11-25. Records preserve the source title, preview-document URL, expediente, procedure, original category, description, and publication date where supplied. Dates are normalized to ISO format. Examples include an employment-selection notice and municipal public works/procurement notices; all categories are retained and marked pending classification by the pipeline.
- Capture evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` in the job workspace.

## Other official municipal pages checked

- The municipal [Urbanismo section](https://www.aytorres.es/urbanismo/) links to [planning maps](https://www.aytorres.es/urbanismo/planos.html), [planning regulations](https://www.aytorres.es/urbanismo/normas.html), urbanization/building ordinances, applications, and an [Información Pública page](https://www.aytorres.es/urbanismo/informacion-publica.html). The maps page lists 17 named map PDFs; these are static reference documents, not a reliable, current list of published planning cases or a feed with project/approval metadata. No verified current planning feed was found, so `proyectos.enabled: false`.
- The municipal [Bandos page](https://www.aytorres.es/bandos/) exposes a single older bando link, “Bando 08 06 2018”, rather than a current paginated/archive notice register. It does not replace the live electronic notice board.
- The site links to the [Boletín Oficial de la Provincia de Jaén](https://bop.dipujaen.es/bopdigital/). This is the general provincial gazette, not a dedicated Torres issue archive or municipal board mirror, so it is outside this municipal capture. The municipality's links to its procurement/profile area resolve to the electronic seat; no separate procurement feed is added.

## Coverage and settings

The captured source is the complete publicly exposed current Gestiona board listing at capture time. Historic exposures are not available through a board archive link on that page. Static urban-planning documents and the old bando page are useful municipal references but do not provide additional current notice feeds. No dates or coordinates were inferred. Licences and schedule are disabled; missing-coordinate jitter is false.
