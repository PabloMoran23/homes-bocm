# Baños de Molgas: notice capture research

Capture reviewed on 2026-12-06 using public, read-only HTTP requests. The live `municipio.anuncios_runner.update` run wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` with `manifest._output_dir` set to `evidence/`.

## Official sources captured

The adapter returns the deduplicated records across these municipal sources, without filtering by subject, category, or date:

- Active Sede notice board: https://concellodemolgas.sedelectronica.gal/board — 1 page visited, 2 notices. Both rows provide title, expediente, procedure (`Procedemento Xenérico`), original category (`Anuncios`), description, publication date, and an official preview-document link.
- Municipal Bandos page/archive: https://concellodemolgas.gal/descargas/ — 1 page visited, 6 downloadable notices. Original source list is retained as `Bandos`. No publication dates were shown on the list.
- Municipal Emprego público page: https://concellodemolgas.gal/emprego-publico/ — 1 page visited, 20 downloadable notices. Original source list is retained as `Emprego público`. No publication dates were shown on the list.
- Municipal Noticias archive: https://concellodemolgas.gal/noticias/ — 8 pages visited, 72 published items, each with a documented publication date and its official article URL. Pages visited were `/noticias/` and `/noticias/page/2/?et_blog` through `/noticias/page/8/?et_blog`; the last page exposed no further-page link. News is included as an official municipal publication stream so notices and other published items are not filtered by topic. The date range shown is 2023-02-22 to 2026-12-03.

Total live result: 100 records (2 Sede, 6 Bandos, 20 Emprego público, 72 Noticias), 11 pages visited, 7 pagination advances, `truncated: false`. All 100 records have a source category and official URL; 74 have publication dates; the 2 Sede rows have expediente, procedure, and description; descriptions are available on 84 rows. The Bandos and employment listings expose 26 downloadable-document links. No source row documented an end date. IDs include a stable source identity and document/page identity.

The Sede's “Arquivo” menu points to https://concellodemolgas.sedelectronica.gal/dossier.1, a catalog entry for requesting archival holdings, not a historic notice-board archive. The Sede's “Urbanismo e Vivenda” menu points to https://concellodemolgas.sedelectronica.gal/dossier.2, a catalog of application procedures. The public municipal website has no verified planning-publication inventory. Accordingly, `proyectos.enabled` is false; the Sede's generic planning application forms are not treated as a planning feed. No reliable public licence register or publication schedule was verified, so those outputs are disabled.

Useful separate official link: the Sede links to the Galicia contractor profile at https://www.contratosdegalicia.gal/portada.jsp. It is an independent procurement service, not part of this municipal notice-board capture. A general provincial gazette is likewise outside the requested municipal-feed scope.

## Validation and limits

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_banos_de_molgas` passes (3 tests). Tests cover a non-urbanism notice, multi-page board traversal, and a downloadable municipal notice without an invented date.

The Sede board displayed only current rows; it does not expose a historic board archive. Older notices available on the municipal site are captured from its Bandos, Emprego público, and Noticias lists. The board and archive pages were reachable during the live capture. Website items without dates remain undated in the output.
