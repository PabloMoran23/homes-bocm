# Bedia municipal capture research

## Official notices

The official source is the Bedia municipal website, whose Spanish and Euskera
notice boards are language mirrors:

- [Municipal board (Spanish)](https://www.bedia.biz/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/default.aspx)
- [Municipal board (Euskera)](https://www.bedia.biz/eu-ES/Izapideak/tablonanuncios/ayuntamiento/Orriak/default.aspx)
- [Latest notices](https://www.bedia.biz/es-ES/Tramites/tablonanuncios/Paginas/ultimos-anuncios.aspx)
- [Public site sitemap index](https://www.bedia.biz/sitemap.xml), which links the desktop and mobile sitemaps and exposes dated notice detail pages back to 2022.

The reader visits the municipal board landing page, latest notices, and each
department list in both languages: Secretaría, Hacienda, RRH/Empleo/Formación,
Área Sociocultural/Euskera, Urbanismo/Obras/Servicios/Medio Ambiente,
Participación Ciudadana, and Alcaldía. It then unions those links with dated
individual notice pages from both sitemaps. Spanish and Euskera copies sharing
the same published notice filename are deduplicated; Spanish detail pages are
preferred when both are available. The final live run visited 89 pages: 20
board/list pages, the sitemap index and its two child sitemaps, and 66 unique
notice detail pages.

Live capture on 2026-12-06 wrote `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json` through `municipio.anuncios_runner.update`.
It returned `status=ok`, 66 records, 88 clicks/page transitions, and
`complete=true`; all 66 IDs were unique. No pages failed. Captured original
categories were:

| Original category | Notices |
| --- | ---: |
| Hacienda | 22 |
| Secretaria | 17 |
| Urbanismo, Obras, Servicios, Medio Ambiente | 10 |
| RRH, Empleo, Formación | 9 |
| Área Sociocultural, Euskera | 5 |
| Alcaldia | 2 |
| Participación Ciudadana | 1 |

All 66 notices document an exposure start and end date; these are stored as
`fecha_publicacion` and `fecha_fin` in ISO format. Start dates run from
2022-11-10 through 2026-11-18; end dates run from 2022-11-30 through
2026-12-31. All records include the issuing authority, source URL, title,
description, original category, and at least one attachment. The pages do not
expose a separate expediente or procedure field. New records remain pending
classification for the shared pipeline.

The general [Boletín Oficial de Bizkaia](https://www.bizkaia.eus/es/boletin-oficial-de-bizkaia)
and the [Basque public procurement portal](https://www.contratacion.euskadi.eus/)
are useful separate sources for broader searches, but neither is a dedicated
municipal board mirror, so they are outside this municipal capture.

## Planning feed

The Ayuntamiento's urban-planning department publishes a verified PGOU
document inventory with initial and provisional approval phase pages:

- [Initial approval phase](https://www.bedia.biz/es-ES/Ayuntamiento/Departamentos/Paginas/fase-aprobacion-inicial-urbanismo.aspx)
- [Provisional approval phase](https://www.bedia.biz/es-ES/Ayuntamiento/Departamentos/Paginas/fase-aprobacion-provisional-urbanismo.aspx)

The adapter writes two planning records with the linked municipal PDFs. The
pages do not state a publication date in the page text and do not provide
verified project geometry; dates and coordinates are therefore left empty and
`publication_ready` is false. This is a documented phase/document feed, not a
complete inventory of all urban development projects. No public municipal
licence register was verified. Licences and schedule remain disabled, and
missing-coordinate jitter is disabled.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bedia`
passes. Tests cover a non-urbanism Hacienda notice, paired-language stable IDs,
and traversal of a two-child sitemap with notices on both pages.
