# Maruri-Jatabe (48061): source research

## Municipal notices

The official municipal site is [maruri-jatabe.eus](https://www.maruri-jatabe.eus/). Its public SharePoint site exposes a paginated, chronological `Noticias` archive in Spanish and a parallel `Albisteak` archive in Basque:

- [Noticias archive (Spanish)](https://www.maruri-jatabe.eus/es-ES/Noticias/Paginas/default.aspx)
- [Albisteak archive (Basque)](https://www.maruri-jatabe.eus/eu-ES/Albisteak/Orriak/default.aspx)
- [Official site sitemap](https://www.maruri-jatabe.eus/sitemap.xml)
- [Official municipal page in the Basque Government local authority register](https://www.euskadi.eus/entidad-local/maruri-jatabe/web01-a2tokiad/es/)

The archive cards link to individual municipal publication pages. Those pages expose the article text and document links in the page body. The adapter reads every page in both language archives and unions entries by their shared article filename, retaining the first Spanish mirror when a bilingual pair exists. It applies no topic, category, or date filter. Pages include public notices across subjects as well as other municipal public information.

### Live capture

The final local capture ran through `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/` on 2026-12-06. It returned `status: ok`, 780 unique records, 309 pagination clicks, and `truncated: false` (`complete: true` in `evidence/anuncios_state.json`). The exposed archive pages contained:

- Spanish: pages 1–156 had records; page 157 was empty and ended the list (777 entries).
- Basque: pages 1–155 had records; page 156 was empty and ended the list (773 entries).
- The union contains 780 records after bilingual deduplication (10 entries occur only in one language list).
- Publication dates are explicit on 776 records and range from `2010-09-24` through `2026-11-19`. Four source entries have no documented publication date and retain no date field.
- All 780 article pages were readable. Article text was available for all 780; 500 records have 629 linked documents in total.
- The source does not expose a separate category, expediente, or procedure field in these archive/article pages; those fields are not inferred.

The local evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The adapter uses the municipality-specific reader because this is a SharePoint archive, not a Gestiona board.

No separate public notice-board endpoint was exposed by the municipal site or its sitemap during this research. The conventional `egoitza.maruri-jatabe.eus` hostname resolves to the same municipal website rather than to a distinct notice-board service. The two public language archives above are the exposed municipal publication lists captured here.

The [Boletín Oficial de Bizkaia](https://www.bizkaia.eus/) is a general provincial gazette, and the [Euskadi procurement profile](https://www.contratacion.euskadi.eus/) is a separate procurement service. Neither is included in this municipal archive capture because neither is a dedicated municipal notice-board mirror or municipal issue archive. They may be useful for those separate publication channels.

## Planning feed and normal project output

The municipality publishes PGOU planning documents on its official site:

- [Documento inicial estratégico – Mayo 2024](https://www.maruri-jatabe.eus/es-ES/Ayuntamiento/pgou/Paginas/documento-inicial-estrategico-mayo-2024.aspx)
- [Avance – Mayo 2024](https://www.maruri-jatabe.eus/es-ES/Ayuntamiento/pgou/Paginas/documento-inicial-estrategico-avance-mayo-2024.aspx)

Both pages were readable and exposed nine PDF links each. The adapter returns two `planeamiento_urbanistico` records with their official document links in the normal project output; no publication date is assigned because the source titles only give a month and year. The local verification output is `evidence/proyectos.jsonl`.

No reliable public register of granted licences or public works schedule was verified. The manifest therefore keeps `licencias.enabled: false` and `schedule.enabled: false`, while retaining the verified PGOU feed with `proyectos.enabled: true`. Missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_maruri_jatabe` passes. Tests cover a non-urban-planning employment notice, stable parsing of explicit dates, and collection across multiple pages.
