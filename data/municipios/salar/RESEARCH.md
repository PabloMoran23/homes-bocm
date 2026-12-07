# Salar: municipal notice-board capture

## Official sources

- Municipal electronic notice board (Gestiona): <https://salar.sedelectronica.es/board/>. The municipality's official website links to its electronic seat from <https://salar.es/contacto/>; the seat exposes the same board from its home page. The shared `municipio.gestiona_board` reader follows the board's “Mostrar más” Wicket request and preserves every listed category without filtering.
- Municipal website: <https://salar.es/>. Its public sitemap and navigation did not expose a separate notice-board, gazette, or public notice archive.
- Transparency portal: <https://salar.sedelectronica.es/transparency>. This is a transparency document catalogue, not a second board or gazette. It was checked while looking for an official archive; no separate public archive of board issues was exposed. Its files are not treated as an additional notice feed.
- Boletín Oficial de la Provincia de Granada: <https://bop.dipgra.es/>. This is the general provincial gazette, not a dedicated Salar issue archive or municipal board mirror, so it is outside this municipal capture. It remains a useful link for municipal publications formally appearing in the BOP.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest's `_output_dir` set to `evidence/`, using the shared Gestiona reader and public read-only access.

- Board URL: <https://salar.sedelectronica.es/board/>
- Capture time: `2026-12-06T02:30:14.705851+00:00`
- Pages visited: the board page and one “Mostrar más” Wicket continuation (2 requests total; `clicks: 1`).
- Result: 25 notices, `truncated: false`, `complete: true`.
- Documented publication dates: all 25 records have a date; range `2013-03-26` to `2026-12-02`. No end date is exposed on these rows.
- Metadata: all 25 records include a title, document UUID, preview-document URL, expediente, original category, procedure, description, and publication date. Categories present are Anuncios (11), Urbanismo (6), Presupuesto (4), Ordenanzas y reglamentos (1), Ayudas y Subvenciones (1), Empleo Público (1), and Órganos de gobierno (1). Categories and procedures are retained as published; capture classification remains pending.
- Evidence output: `evidence/anuncios.jsonl` (25 records) and `evidence/anuncios_state.json` (`complete: true`).

The electronic board's accessible list included notices across employment, budget, ordinances, subsidies, elections, environmental licensing, and urban planning. The “Mostrar más” control reached its end; no separate historic-board archive link or other dedicated municipal board was found. This result describes the public records the official board exposes now, not a claim that the board is a complete historical archive. No independent, maintained municipal planning feed was verified, so `proyectos.enabled` is false; urban-planning notices shown on the board are included in the announcement capture. Licences and schedule are disabled, and missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_salar` passed. The test exercises a non-urban-planning employment notice and follows a second board page.
