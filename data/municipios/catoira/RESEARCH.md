# Catoira: notice board and municipal feeds

Research and live capture verified on 2026-12-05.

## Official notice sources

- General electronic notice board: <https://catoira.sedelectronica.gal/board>
- Official electronic office sitemap: <https://catoira.sedelectronica.gal/sitemap.0>
- Official office home, which links the notice board: <https://catoira.sedelectronica.gal/info.0>
- Municipal website: <https://catoira.gal/> (its news archive is municipal news, not a second official notice board).

The sitemap presents the general board and eight dedicated category boards. The adapter fetches the complete set and deduplicates by the source document ID. The categories are Anuncios, Axudas e Subvencións, Bandos, Emprego Público, Ordenanzas e regulamentos, Órganos de goberno, Orzamento, and Urbanismo. Three categories were explicitly empty during the capture (Órganos de goberno, Orzamento, Urbanismo). The general board exposes a Wicket “Máis” control, handled through the shared Gestiona reader. The listed category pages had no further page control. The sitemap and board pages did not expose a distinct historical archive endpoint. The active lists themselves included older published entries, including records from 2018.

This is the municipal board on Catoira's official `sedelectronica.gal` host. Its documents are direct official preview-document links. I found no separate dedicated municipal mirror hosted by a diputación. General BOPPO notices, the independent state procurement service, and municipal website news are useful but independent feeds and are not part of this board capture.

## Capture

The live run used `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. It visited all nine board URLs; the general board required one “Máis” request. Result: 19 unique notices, `truncated=false`, complete state. The result is preserved in [`evidence/anuncios.jsonl`](../../../evidence/anuncios.jsonl) and [`evidence/anuncios_state.json`](../../../evidence/anuncios_state.json).

Counts by original board category: Emprego Público 7, Anuncios 5, Bandos 4, Ordenanzas e regulamentos 2, Axudas e Subvencións 1, Órganos de goberno 0, Orzamento 0, Urbanismo 0. No subject filter was applied. All 19 records included a title, official preview URL, publication date, expediente, procedure, original category, and description. The shared reader preserved source document UUIDs and the publication dates normalized to ISO form. Observed publication-date span: 2018-12-18 to 2026-12-02. The reader did not expose separate attachment links in the board listing; each preview URL is retained as the record URL.

## Planning and other coverage

I did not verify a reliable public planning inventory or planning feed. The official Urbanismo category was empty in this capture and is not an authoritative inventory of planning instruments. Accordingly `proyectos.enabled=false`; no planning records are represented as complete. `licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false` are set as required. The general BOPPO and procurement feeds are not treated as missing pieces of the municipal board.
