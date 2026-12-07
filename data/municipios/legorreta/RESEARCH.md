# Legorreta: notice and planning source audit

Capture checked on 2026-12-06 using anonymous, read-only HTTP requests.

## Notice sources

- Municipal notice board: <https://www.legorreta.eus/es/ayuntamiento/tablon-de-anuncios>. The page lists municipal notices and embeds public Dropfiles folders, including the current board and planning-document folders. The adapter reads the page and recursively visits every exposed Dropfiles category; it does not select by subject, date, or category.
- Municipal employment list: <https://www.legorreta.eus/es/ayuntamiento/oferta-laboral?catid%5B0%5D=29&view=frontlist>. The public table currently exposes one older recruitment result. It is included even though the row has no publication date.
- Municipal rules library: <https://www.legorreta.eus/es/ayuntamiento/normativa-municipal?catid%5B0%5D=49&view=frontlist>. Its public categories are recursively traversed, including municipal subsidies, fiscal ordinances, other ordinances, and planning rules.
- Official Gipuzkoa e-sede archive: <https://udal.egoitza.gipuzkoa.eus/PortalV/7.00/Default.aspx?entidad=52&idioma=es-ES>. The municipal public-documents search exposes the dedicated “Edictos municipales” (type 66) and “Bando” (type 72) archives. The adapter selects each type through the public form, discovers its available years, and reads all year result pages. This is Legorreta’s dedicated municipal archive hosted by the Diputación, not the general BOG.

The live run visited 56 municipal-site pages (three list roots and 53 exposed category pages), plus the e-sede home, two category-search forms and six archive-year result pages. The category pages yielded 279 raw file rows before deduplication; the public municipal sources contributed 184 unique records. The e-sede archive contributed 15 more records. Total: 199 unique notices/publications, all emitted as pending classification. The e-sede annual result pages each fit on one page; the adapter’s WebForms pagination traversal remains enabled for future multi-page results. No pages failed or looped; the capture state is complete (`truncated: false`).

## Capture fields

- 199 records include an absolute source URL and at least one absolute attachment URL.
- 183 records have an explicit source “Date added” parsed to ISO `YYYY-MM-DD`; the range is 2018-07-13 through 2026-11-04. The public e-sede result rows do not show publication dates, so their 15 dates remain empty. No document dates were inferred from titles or expediente text.
- The 15 e-sede records retain their original category, expediente code, visible description/title, and official download URL. The municipal Dropfiles records retain their visible category, file ID, title, source date where present, and file URL.
- The output includes employment, subsidies, rules, tax and fiscal notices, planning stages and documents, notifications, and the other items exposed in the official lists. There are no keyword or date filters.

The municipal site also links the “Perfil del contratante”; its independent procurement platform is not a municipal notice-board mirror. The general Boletín Oficial de Gipuzkoa is likewise outside this municipal capture. These independent feeds are not treated as missing board pages.

## Planning output

The municipal site provides a named planning inventory with four active folders: “Ajoain: Modificación puntual de las Normas Subsidiarias de Planeamiento de Legorreta” (25 linked documents), “Modificación puntual de las áreas urbanas 5.1.2 «San Miguel», 5.1.3 «Ola» y 5.3.2 «Estación de servicios»” (18), “PGOU” (70), and “Segunda Modificación Puntual de las NNSS del ámbito 5.2.1 «Kale Nagusia»” (11). The normal project output is enabled and records those four initiatives separately from announcement capture. The source does not provide verified project geometry or explicit project approval dates; those fields are left empty and `publication_ready` is false. Licences and schedule remain disabled; missing-coordinate jitter is false.

## Verification

- `python -m unittest municipio.test_legorreta`: 4 tests pass, including a non-urbanism employment/subsidy notice and a two-page archive pagination fixture.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to the supplied evidence directory: 199 rows, 0 page-turn clicks, not truncated.
- Live project inventory check: 4 planning projects, with 11–70 linked documents per project folder.
