# Sangüesa / Zangoza

## Official announcement sources

The municipal electronic office identifies itself as Sangüesa / Zangoza and links to its electronic notice board. The primary board is the public Sedipualba list at [Anuncios publicados](https://sedeelectronica.sanguesa.es/tablondeanuncios/default.aspx). It exposes the current notices without category filtering. Each notice detail page provides its publication/validity period and document download links. Individual source category, procedure, description and expediente fields are not displayed in these public details; the capture leaves unavailable values empty and retains document titles/URLs.

The same board links to [Obtener certificados de publicación](https://sedeelectronica.sanguesa.es/tablondeanuncios/default.aspx?pub=false), which is the public **Histórico de anuncios retirados** view. It provides all years (2011–2026) and a page selector. The reader traverses each listed page and accepts the final response only when the site explicitly says “No se han encontrado anuncios”. The current live read exposed 120 retired notices over four nonempty pages and an empty fifth-page response. No access denial was encountered.

The municipal website separately labels [Tablón de Anuncios](https://www.sanguesa.es/tablon/) in its navigation. Its five public archive pages contained 21 notice posts in category “Tablón”; all post details were read and unioned with the Sedipualba capture. The municipal website provides descriptions and attached documents for those posts. Where a post reproduces a BON item, the BON link remains an attachment/source link on the notice; the general [Boletín Oficial de Navarra](https://bon.navarra.es/) is not crawled as an independent feed. The electronic office also links to the Portal de Contratación de Navarra and the national procurement platform; these separate procurement services are outside the municipal notice capture.

## Live announcement capture

The capture was run through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. It completed with `status: ok`, `complete: true`, and 152 unique records. `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the resulting records and state.

- Sedipualba: one current-list page (12 notices), five archive responses (four pages with 30 notices each, followed by the confirmed empty page), and 132 notice detail pages for the union of current and retired records.
- Municipal website mirror: five listing pages and 21 notice detail pages.
- Total: 11 list/archive pages and 153 detail pages. One cross-site copy of the parks notice was merged while retaining both official URLs; the result has 152 unique stable IDs. Eight pagination requests were needed across the two sources.
- 137 records have a documented publication date (range `2023-10-02` to `2026-11-26`): all 132 Sedipualba notices and five municipal website posts with an explicit BON publication date. Other website dates remain in the captured description instead of being assigned a publication-date meaning. The Sedipualba list documents 130 non-sentinel end dates; its `31/12/9999` display sentinel is left empty.
- All 21 website posts retain the original category `Tablón`; Sedipualba does not expose a per-notice category in its public listing or detail pages. The source does not expose procedure values. 3 records include an expediente/anuncio code in the municipal website text.
- 150 records have attachments, with 486 attachment links in total. The detail pages were accessible. No failed pages or page caps remain in the capture.

## Planning feed

The municipality’s [transparency page for plans and urban agreements](https://www.sanguesa.es/transparencia/urbanismo-obras-publicas-y-medioambiente/planes-de-ordenacion-urbana-y-convenios-urbanisticos/) lists subject areas but does not publish an inventory or records there. The reliable feed is the Gobierno de Navarra’s [Sistema de Información Urbanística de Navarra (SIUN)](https://www.navarra.es/es/territorio-paisaje-y-urbanismo/descargas), whose official [current municipal planning inventory](https://datos.gob.es/es/catalogo/a15002917-inventario-de-planeamiento-urbanistico-municipal-vigente1) links the municipal instrument to its [SIUN record](https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumento/10003) and [BON publication](http://www.navarra.es/home_es/Actualidad/BON/Boletines/1999/84/Anuncio-25/). The inventory identifies Sangüesa / Zangoza (municipality code 216) as having a vigente “Plan Municipal”.

The adapter reads the official SIUN shapefile’s DBF table and emits this one current planning instrument to the normal projects output. The dataset catalog reports an update date of `2026-04-15`. It does not provide verified project geometry or a project-specific publication date, so coordinates and dates remain empty and `publication_ready` is false. Licences and schedule are disabled; missing-coordinate jitter is disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sanguesa` passes both deterministic tests. Coverage includes a non-urbanism employment notice and pagination through a multi-page archive list.
