# Research: les Coves de Vinromà

## Official notice sources

- Municipal electronic sede, home and notice board: <https://lescovesdevinroma.sedelectronica.es/info.0> and <https://lescovesdevinroma.sedelectronica.es/board/>.
- Municipal website: <https://www.lescovesdevinroma.es/>. Its public page links to the electronic sede/notice board; it did not expose a distinct second notice list or archive.
- The Gestiona board page was publicly readable over HTTPS. Its table is the municipal notice list for all categories; the captured active row was not filtered by category or subject. The page had a description search box but no archive link, date-range archive, or “show more” control at capture time. The shared reader handles any “show more” pages when present.
- The general BOP de Castelló and independent procurement service are not included as feeds: neither is a dedicated municipal notice board or issue archive for this municipality. The municipal board is not marked incomplete for omitting those separate services.

## Live capture

Executed with `municipio.anuncios_runner.update` and `manifest._output_dir` set to the supplied `evidence/` directory.

- Feed: `https://lescovesdevinroma.sedelectronica.es/board/`
- Pages requested: 1 initial board page; 0 pagination requests (the page exposed no continuation control).
- Result: 1 notice, complete according to the exposed board page; no access error or truncated-page signal.
- Available source metadata: title `DECRETO 2026-0478 [RESOLUCIÓN DE ALCALDÍA]`; expediente `1055/2026`; procedure `Autorizaciones`; original category `Anuncios`; description `Habilitación del día 7 de diciembre de 2026 para la apertura de establecimientos comerciales.`; publication date `2026-10-27`; official preview URL <https://lescovesdevinroma.sedelectronica.es/preview-document/596ec723-04b9-4881-a0e6-64a7b6409883>. No end date was shown. The notice is non-urbanism and was retained.
- Evidence files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning and other municipal feeds

The municipal website did not expose a planning inventory, map, or project feed. Official planning notices are published in the DOGV, including a 2024 notice about modification 1-2024 of the subsidiary planning rules, but those are individual statutory publications, not a reliable ongoing municipal project feed. Accordingly `proyectos.enabled` is `false`; no dates, projects, or coordinates are inferred. `licencias.enabled` and `schedule.enabled` are also `false`, and missing-coordinate jitter is disabled.

Official references checked:

- DOGV notice of modification 1-2024: <https://dogv.gva.es/datos/2024/04/29/pdf/2024_3181.pdf>
- DOGV environmental and territorial strategy notice for modification 1/2024: <https://dogv.gva.es/datos/2025/06/04/pdf/2025_17630_es.pdf>
