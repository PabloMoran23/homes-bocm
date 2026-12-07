# Monistrol de Montserrat — INE 08127

Live capture checked 2026-12-05 UTC (2026-12-06 local time). All 1,230 records from the official municipal e-Tauler were returned; no thematic or date filtering was applied. The municipal feed is hosted by AOC at `tauler.seu-e.cat` and linked from the municipality's own site and the Consell Comarcal del Bages e-Tauler directory.

## Official sources

- Municipal electronic seat: https://www.monistroldemontserrat.cat/seu-electronica-?lang=ca — lists the “Tauler d'anuncis” and states that e-Tauler is the official publication service. The dedicated municipal board page is https://www.monistroldemontserrat.cat/seu-electronica-/tauler-danuncis.
- Board entry URL: https://tauler.seu.cat/inici.do?idens=812710007 — this redirects to the current AOC application host. Its official public API is `https://tauler.seu-e.cat/api/edictes`.
- Official Bages directory: https://www.ccbages.cat/e-serveis/etauler/ — explicitly links “Ajuntament de Monistrol de Montserrat” to the same dedicated board. This confirms it is a municipal mirror, not a general provincial feed.
- The municipal site also exposes its institutional “Avisos” page/RSS through the main site navigation. These are general municipal news/notice items and do not appear to be a separate official edict board; the authoritative e-Tauler remains the capture source. The institutional bulletin page is https://www.monistroldemontserrat.cat/serveis-municipals/373-butlleti-municipal; it is a periodic informational publication, not an official gazette carrying the complete municipal notice register.
- The general BOP de Barcelona and independent procurement platform are not included as feeds; they are outside the dedicated municipal board scope. They are useful for cross-reference only.

## Capture and coverage

The adapter requests the public e-Tauler API without authentication. It captures both current exposure (`state=1`) and the public archive (`state=2`), using page size 25 and following the API's `totalPages` value. On the live run, it visited 1 active page and 49 archive pages (50 API pages total), yielding 9 active and 1,221 archived notices; deduplication produced 1,230 unique records. Result: `truncated=false`, `complete=true`, 48 continuation pages/clicks. Active and archived IDs are stable AOC edict IDs namespaced by a SHA-256 digest.

Published dates available in the returned records ranged from 2016-05-06 through 2026-11-30; exposure end dates were present on 1,226 records. Titles, descriptions, AOC category/provenance classifications, publication dates, end dates, edict IDs and public detail URLs are retained where supplied. The summary API did not return procedure/expediente fields or attachment links for these rows, so none were inferred. No dates are synthesized.

Live output and state are preserved under `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The municipal home site's planning/normativa pages offer static POUM and regulation information, but no reliable, structured feed of active planning cases was verified. Therefore `proyectos.enabled=false`; this is a planning-feed coverage limitation and does not limit notice capture. Licences and schedule are disabled; missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_monistrol_de_montserrat` — parser, non-urbanism notice, and full multi-page active/archive pagination tests.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` — 1,230 rows, 48 continuation pages, not truncated.
