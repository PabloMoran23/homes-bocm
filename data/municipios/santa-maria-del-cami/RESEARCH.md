# Santa Maria del Camí — research

## Notice sources

- Official active board: [Gestiona board](https://ajsantamariadelcami.sedelectronica.es/board/). The municipality's [electronic seat](https://ajsantamariadelcami.sedelectronica.es/info.0) links this board. It was read with the shared `municipio.gestiona_board.read_board` reader, which uses the session-bound “Mostrar más” pagination. The live capture visited one listing page, followed zero “Mostrar más” calls, and returned 1 notice with `truncated=false`.
- Official municipal notice archive: [Anuncis](https://ajsantamariadelcami.net/ca/anuncis). Its text describes notices and calls across different categories and links to detail pages with attachments. Four entries were listed; all four detail pages were visited. The date filters were empty, and no pager was exposed. Dates and original categories/procedures were not supplied on those records, so these fields are left empty. Document titles are retained as attachment titles; dates embedded in attached document names are not treated as notice publication dates.
- Archive detail pages visited: [Auxiliar de Biblioteca](https://ajsantamariadelcami.net/ca/anuncis/oferta-generica-soib-auxiliar-de-biblioteca-no-oferta-04-023-002764), [Agent d'Ocupació i Desenvolupament Local](https://ajsantamariadelcami.net/ca/anuncis/borsa-de-treball-dagent-docupacio-i-desenvolupament-local-mitjancant-oferta-generica-traves), [Arxiver/a](https://ajsantamariadelcami.net/ca/anuncis/oferta-generica-soib-darxivera-no-oferta-04-2022-006058), and [Procés unificat de policia](https://ajsantamariadelcami.net/ca/anuncis/proces-unificat-cobrir-les-places-de-la-categoria-de-policia).
- The site presents a general provincial or procurement feed nowhere as part of this dedicated municipal capture. Independent procurement and the general BOIB are outside this board scope.

The two lists are combined by stable source-specific IDs. In the evidence capture, the result was 5 unique notices: 1 Gestiona and 4 municipal archive entries. Six HTML pages were visited in total (the Gestiona board, the archive listing, and four archive details); the Gestiona reader followed 0 additional-page calls and the archive had no next-page link. The current Gestiona notice explicitly gives publication date `2026-11-25`, expediente `1700/2026`, procedure `Drets i Deures Retributius`, category `Anuncis`, and description `Convocatòria carrera professional 2026`. The Drupal archive provided titles and attachment URLs; no explicit publication dates, category, or procedure were present. The archive includes employment notices and a police selection notice, demonstrating that capture does not filter by subject.

## Planning and other feeds

- The municipality's [Urbanisme page](https://ajsantamariadelcami.net/ca/urbanisme) links to the Consell de Mallorca's urbanism archive, the [MUIB official planning map](https://www.illesbalears.cat/sites/muib/ca/aplicacions_de_consulta-69600/), and the [Pla Territorial Insular de Mallorca](https://www.conselldemallorca.es/es/urbanismo). These are useful planning references, but the inspected municipal page offers no active project/plan proceedings list to ingest as normal project rows. Therefore `proyectos.enabled=false`.
- No reliable public municipal license register was verified; `licencias.enabled=false`.
- Schedule capture is not configured (`schedule.enabled=false`).

## Coverage and limitations

Both official municipal lists were reachable and returned records. The Gestiona reader reports complete pagination. The website archive had one list page and four detail pages, with no accessible archive pager. The archive has date filters but does not publish an explicit total count; therefore this captures all entries exposed by the unfiltered listing, but cannot independently establish whether older or withdrawn records are retained outside that listing. No pages failed in the local capture.

## Evidence

The live local `anuncios.jsonl` and `anuncios_state.json`, plus preserved source HTML for the board and archive/detail pages, are stored in the job's `evidence/` directory.
