# Villanueva del Duque — INE 14070

Research and live capture: 2026-12-06. Public read-only requests only.

## Notice sources and coverage

Canonical municipal e-office board: [https://sede.eprinsa.es/vnuevadq/tablon-de-edictos](https://sede.eprinsa.es/vnuevadq/tablon-de-edictos). The public URL returned HTTP 200, but only a 6,877-byte JavaScript application shell with no rendered board entries or exposed public list data. The capture cannot confirm the canonical EPRINSA board's contents, so `BoardResult.truncated` and `anuncios_state.complete` remain false. This is a source coverage gap, not a confirmed empty board.

Two public municipal alternatives were verified and captured as a deduplicated union:

1. [Villanueva del Duque Informa (BandoMovil archive)](https://www.bandomovil.com/web_widget.php?municipio=villanuevadelduque&pag=1). The municipality's own site identifies this as its municipal information service and says it distributes all municipal bandos, announcements, news, and information: [municipal service announcement](https://www.villanuevadelduque.com/una-aplicacion-movil-informara-a-partir-de-hoy-de-toda-la-informacion-municipal-de-villanueva-del-duque/). The public archive exposed pages `pag=1` through `pag=76`; all 76 were visited. It yielded 1,882 records, with no keyword/category/date filter. Each had a published timestamp, normalized to a date from 2016-08-09 through 2026-11-12, original displayed category, title, detail URL, and body text. The archive included 1,587 attached `userFiles` links. Categories and counts: Cultura 1,217; Info General 377; Deporte 95; Empleo 73; Educación 42; Sanidad 28; Medio Ambiente 20; Urbanismo 20; Servicios Sociales 6; Economía 4.
2. [Municipal website Bandos archive](https://www.villanuevadelduque.com/category/bandos/). All 3 pagination pages were followed, and all 30 linked notices were read. Captured title, official post URL, Bandos category, available body text and uploaded document/image links. These older posts did not expose a complete publication date in machine-readable content, so their date fields are blank. IDs use a stable SHA-256 prefix of the canonical post URL. No records overlapped by source identity with BandoMovil; both sources are retained.

The resulting local capture at `evidence/anuncios.jsonl` has 1,912 records (1,882 BandoMovil and 30 WordPress Bandos); `evidence/anuncios_state.json` records `complete: false` because EPRINSA itself remains unreadable. All captures are marked pending classification by the shared pipeline. Publicly available categories, dates, source descriptions, and attachment links are preserved; no dates were inferred for the WordPress posts.

## Other official feeds and exclusions

The municipal website also links a [Perfil del Contratante](https://www.villanuevadelduque.com/perfil-del-contratante/), which is a separate procurement service and outside this capture. The [Boletín Oficial de la Provincia de Córdoba](https://bop.dipucordoba.es/) is a general provincial gazette, not a dedicated municipal issue archive; it is also outside the municipal capture. Neither is counted as a missing municipal board feed. The WordPress Bandos category above is the dedicated municipal archive found on the main official site.

No reliable public planning inventory/feed was found after checking the official municipal website and transparency portal. `proyectos.enabled` is therefore false. Licenses and schedules are disabled; missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villanueva_del_duque -v`: 3 tests pass. Tests cover a non-urbanism notice, BandoMovil pagination, and the municipal WordPress Bandos pagination parser.

Live run used `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/`: 1,912 rows, 77 continuation pages across the two archive sources, `truncated: true` for the inaccessible EPRINSA list. The local artifacts are evidence only and are not committed as additional municipal files.
