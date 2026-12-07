# Xerta: notice-board and planning source research

## Notice sources

The municipal [Seu-e portal](https://seu-e.cat/ca/web/xerta) links its **Tauler d'edictes** to the dedicated Xerta e-TAULER board at [https://tauler.seu.cat/inici.do?idens=4305210007](https://tauler.seu.cat/inici.do?idens=4305210007). The official board entry currently redirects to the AOC e-TAULER application shell. Its public entity-scoped RSS feed is [https://tauler.seu-e.cat/api/rss?ens=4305210007&locale=ca](https://tauler.seu-e.cat/api/rss?ens=4305210007&locale=ca), and it is configured as `anuncios.board_url`.

The e-TAULER feed is the source for every notice, regardless of subject. Its live RSS metadata reported `totalResults=43`, `itemsPerPage=100`, and `startIndex=1`; the reader visited one feed page and returned all 43 records with `truncated=false`. IDs use the entity code and e-TAULER edict ID. All 43 records had a title, description, publication date, edict ID, and absolute official detail URL. Publication dates ranged from `2015-04-27` through `2026-12-03`. The RSS feed did not provide an expediente, source category, procedure, or attachment URL. A sampled public detail URL returned only the application shell to the non-browser reader, so those fields were left empty. No distinct public historical-search/archive link was exposed in the inspected municipal board entry; the live feed itself returned all 43 notices it advertised.

The live capture was run with `municipio.anuncios_runner.update` and the manifest output directory set to `evidence/`. It wrote 43 pending-classification rows to `evidence/anuncios.jsonl` and a complete state to `evidence/anuncios_state.json`. Raw feed and planning-page snapshots are preserved as `evidence/xerta-etauler-rss.xml` and `evidence/xerta-planejament.html`.

## Planning source

Xerta's [official transparency planning inventory](https://seu-e.cat/ca/web/xerta/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) contains named POUM modification records with linked planning documents. The deterministic parser returned 12 records and 79 linked documents from the one page visited. The source lists no publication dates or verifiable project geometry; dates are left empty and the records are marked not publication-ready. This verified municipal planning inventory is enabled as the normal `proyectos` output.

## Scope and useful links

- The [municipal notice board](https://tauler.seu.cat/inici.do?idens=4305210007) and its dedicated [AOC RSS feed](https://tauler.seu-e.cat/api/rss?ens=4305210007&locale=ca) are included.
- The [Seu-e sitemap](https://seu-e.cat/ca/web/xerta/mapa-web) also lists the edict board, planning information, and transparency sections. No separate municipal notice board was found there.
- Xerta's [buyer profile](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&idCap=13979051) is a separate procurement service; the Diputació de Tarragona's [general announcement board](https://seuelectronica.dipta.cat/ca/tauler-d-anuncis) and the general BOPT are separate provincial feeds. They are useful references but are not dedicated Xerta board mirrors, so they are not part of this municipal capture.

The RSS page is the sole notice feed visited during the live capture. The planning inventory is one additional official page, captured separately from announcements. The public detail shell prevented attachment and additional catalog metadata extraction, but it did not prevent collecting the complete RSS list. Licenses and schedules remain disabled; missing geocodes are not jittered.

## Verification

Run the deterministic parser tests with:

```sh
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_xerta
```

The tests cover a non-urbanism employment notice and a multi-page RSS response with deduplication.
