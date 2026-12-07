# Cornellà del Terri — INE 17056

## Official sources checked

- [e-Seu municipal home](https://seu-e.cat/ca/web/cornelladelterri/seu-electronica) and [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/cornelladelterri/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis): both respond HTTP 200. The board identifies itself as covering acts, agreements, edicts, calls, rules and plans. The anonymous board response contains explanatory text but no notice rows or downloadable board archive, so it cannot currently be parsed as a notice feed.
- [Municipal Edictes BOP page](https://cornelladelterri.cat/seu-electronica/edictes-bop/): HTTP 200. This is a dedicated municipal page that republishes municipal BOP edicts with direct PDF links hosted by the Diputació de Girona. It exposes ten current items in its public HTML. Captured all ten without topic filtering. The newest checked examples span 2026 BOP issues 165-0 through 229-0 and include subsidy, personnel/governance, works, ordinances and budget notices.
- [Municipal notice index on e-Seu](https://seu-e.cat/ca/web/cornelladelterri/govern-obert-i-transparencia): links to the electronic board. No other notice list was discoverable there. The municipality's [Edictes BOP page](https://cornelladelterri.cat/seu-electronica/edictes-bop/) is the only public notice list from which records could be extracted in this capture.

## Capture and known gaps

The adapter visits one page, parses each `.hungryfeed_item`, follows only a next-page link explicitly present in the returned HTML, and deduplicates by BOP exercise/issue/edict number (with a URL hash fallback). It preserves the municipal source page, direct PDF URL, title, source description and edict number. The page labels exercise, BOP issue and edict number; it does not expose publication or end dates, category or procedure in the extracted listing, so those fields remain empty. No date was inferred from issue numbers or crawl time.

Live `municipio.anuncios_runner.update` capture on 2026-12-06 wrote 10 notices to `evidence/anuncios.jsonl`; `evidence/anuncios_state.json` reports `complete: false`. Coverage is partial: the e-Seu board exposes no rows to anonymous HTML, and the municipal BOP page renders a ten-item current feed without a pagination/archive link. The adapter marks the result truncated to protect against retiring notices from this incomplete list. No general BOP feed or independent procurement portal is included. The linked municipal BOP PDFs remain useful official documents.

No reliable municipal planning inventory was verified. The accessible page is a notice mirror with mixed subjects rather than a planning feed, so `proyectos.enabled` is false. No granted-licence register was verified. Licences and schedule are disabled; missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cornella_del_terri`: 2 tests passed, including a non-urbanism governance notice and an explicit next-page link.
- Live reader returned status `ok`, 10 rows, 0 subsequent-page clicks, and `truncated: true` because the official mirror exposes a bounded current list and the separate e-Seu board has no parseable anonymous rows.
