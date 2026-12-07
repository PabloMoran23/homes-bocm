# Candamo — municipal capture research

Capture checked on 2026-12-06. The official municipality site identifies the electronic notice board as the place to find public information: [Documentos sometidos a información pública](https://www.candamo.es/documentos-sometidos-a-informacion-publica).

## Official announcement sources

- Current municipal board: [https://candamo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/](https://candamo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/). The list and all item detail pages are publicly readable without login. The reader visits the list and follows every explicit next-page link; it then reads every notice detail page. This run visited the list once and 12 details (13 HTML pages total), with no next-page link or loop.
- RSS exposed by that board: [https://candamo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx](https://candamo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx). Checked as a second public view; it contained the same current 12 active notices and did not reveal a separate archive.
- Official legacy board link exposed on the new sede: [https://candamo.sede.e-ayuntamiento.es/action/custom?method=enter&page_index=1](https://candamo.sede.e-ayuntamiento.es/action/custom?method=enter&page_index=1), described by the sede as access to records before 2026-03-19. Its public notices search endpoint [https://candamo.sede.e-ayuntamiento.es/informacionpublica/infopublica.action](https://candamo.sede.e-ayuntamiento.es/informacionpublica/infopublica.action) was checked both at the default view and with `?edictos=1`; each showed “No se ha encontrado ninguna publicación para la búsqueda.” The landing page exposes no result pages or public notice list to enumerate. Thus historic records in this legacy system could not be verified or captured; `BoardResult.truncated` is true and the runner state records `complete: false` to preserve current records without claiming full historical coverage.

## Capture result and fields

The live `municipio.anuncios_runner.update` run wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: 12 unique current notices, all 12 with explicit exposure start/end dates and a document attachment link. Start dates span 2026-10-02 through 2026-12-03; end dates span 2026-12-10 through 2027-06-06. The active list includes employment notices, a solar planning notice, public-fee notices, an estate/testament notice, a council act and minutes; no subject filter was applied. Item detail pages supply an announcement number, title, explicit exposure start, and attachment display name plus open/download links. The board does not expose a distinct category, procedure, expediente, or description field in the captured public record, so those remain empty.

The standalone RSS contains the same set, rather than a separate municipal gazette. References to BOPA items in individual titles remain captured as board notices; the general [BOPA](https://sede.asturias.es/bopa) and the [State public procurement platform](https://contrataciondelestado.es/) are separate feeds, so they were not joined to this municipal board capture. The municipal sede also links its profile on the procurement platform, but that is not a dedicated notice board or municipal issue archive.

## Planning coverage

No reliable, structured municipal planning/project inventory feed was found. The exposed planning-related item (solar plant implantation) is captured among all notices, but that single notice does not establish a complete planning register. Accordingly, `proyectos.enabled` is false. Licences and schedule are disabled; missing-coordinate jitter is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_candamo` passed (3 tests): broad non-urbanism notice parsing, an explicit next-page link, and detail date/attachment parsing. The live runner returned `status=ok`, `rows=12`, `truncated=true` due solely to the unevaluable legacy archive.
