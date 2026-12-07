# Campillo de Llerena — INE 06029

Verified live on 2026-12-06. The capture returns 14 official municipal notices. Newly captured rows stay `pendiente` for the shared classification pipeline; the source's own notice titles and available expediente identifiers are preserved.

## Official notice sources

- [Gestiona electronic notice board](https://campillodellerena.sedelectronica.es/board/) — HTTP 200. The shared Gestiona reader confirmed the board's explicit empty-state message (“No se han encontrado elementos”). It returned 0 rows, 0 pagination clicks, complete. This is a verified empty board, not a reader failure.
- [Municipal Atom tablón](https://campillodellerena.es/atomtablon.php) — HTTP 200, valid Atom feed titled “Ayuntamiento de Campillo de LLerena (Tablon)”. One entry, “Bandoemail”, links to the municipality's own page and has an explicit entry update date of 2016-05-18. The feed-level `updated` timestamp is not used as a notice date. Its legacy age and single-entry size mean this feed does not establish a current active notice archive.
- [Municipal “Anuncios en el BOP” archive](https://campillodellerena.es/bop.php) — HTTP 200. This is the municipality's dedicated listing of Badajoz BOP notices, not the general BOP issue feed. It lists 13 notices with direct [BOP detail links](https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=164342&FechaSolicitada=202609230000). All 13 listed records were captured. The page exposed no next-page link or other archive pagination during this read. Dates are explicitly shown in the municipal list; captured range: 2025-12-17 through 2026-09-23. Titles and expediente/publication numbers are retained. The listing gives no separate category, procedure, description or attachment links beyond the BOP notice URL, so those fields remain empty.
- The municipal homepage [“Tablón de Anuncios” link](https://campillodellerena.es/) points to the Atom tablón feed above; it is not a separate list. The [municipal BOP listing](https://campillodellerena.es/bop.php) is the dedicated municipal mirror captured here. The general [BOP de Badajoz](https://www.dip-badajoz.es/bop/) and independent procurement services are not scraped as general feeds.

## Capture and coverage

`CampilloDeLlerenaAyuntamientoAdapter.read_anuncios` unions deduplicated results from the shared Gestiona reader, the municipal Atom tablón, and the municipality-filtered BOP archive. BOP IDs use the stable BOP announcement identifier; Atom IDs hash the stable Atom entry ID. Pagination follows exposed BOP `rel=next`/“Siguiente” links with a 50-page guard and marks the result truncated on a repeated page, read failure or guard exhaustion. During the live capture there was no BOP continuation link, no loop and no failed page. `anuncios_state.json` reports 14 rows and `complete: true`.

Visited public source pages: the Gestiona board, the municipal BOP archive and the Atom tablón. The 13 BOP detail targets are preserved in each record; they were not separately fetched because the municipal archive is the captured index and directly supplies each notice's full title, date and expediente. Capture evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

No reliable official feed of planning instruments or planning projects was verified, so `proyectos.enabled` is false with that scope recorded in the manifest. Licences and schedule remain disabled. No dates are inferred from crawl time, and no coordinates are emitted.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_campillo_de_llerena` — 2 tests passed, including a non-urbanism subsidy notice and traversal metadata for a multi-page source.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/` — status `ok`, 14 rows, 0 Gestiona clicks, not truncated.
