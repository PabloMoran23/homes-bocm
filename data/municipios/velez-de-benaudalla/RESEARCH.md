# Vélez de Benaudalla — INE 18184

## Official notices

The official sede is linked from the municipal website's [Sede electrónica page](https://www.velezdebenaudalla.es/es/2-servicios/12-sede-electronica). It is an esPublico Gestiona site. Its [municipal notice board](https://velezdebenaudalla.sedelectronica.es/board/) is public and answered HTTP 200 on 2026-12-06. The reader recognized the Gestiona listing and followed its Wicket “Mostrar más” pagination. The [sede home](https://velezdebenaudalla.sedelectronica.es/info.0) points users to that board; no separate public archive or alternative board was exposed on the board page. The municipal website's homepage also has a “Tablón de anuncios” block, but its links are selected CMS news/resource pages (for example, [the Plan Municipal de Vivienda notice](https://www.velezdebenaudalla.es/es/noticias/162-plan-municipal-de-vivienda-y-suelo-del-municipio-de-velez-de-benaudalla)), not a separately paginated or archived board. It is documented as a useful link, not treated as an exhaustive notice feed.

The shared `municipio.gestiona_board.read_board` reader is configured directly through `anuncios.enabled: true` and the official `anuncios.board_url`. No subject, category, or date filtering is applied. The source's original `categoria` and `procedimiento` are retained alongside title, description, expediente, explicit publication date, stable Gestiona identity, and official document preview URL. The board did not expose a closing date or separate attachment URLs in its listing rows.

## Live capture and coverage

Live capture ran with `municipio.anuncios_runner.update`; `manifest._output_dir` pointed at the requested `evidence/` directory. On 2026-12-06 the response was `status: ok`, 289 notices, 14 pagination clicks, and `truncated: false` (`complete: true`). This is one initial listing plus 14 paginated batches. Dates explicitly exposed by the source range from `2011-01-04` through `2026-12-04`; all 289 records had a publication date, title, source URL, category, procedure, expediente and description. No end dates were present. The capture is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

All eight source categories are represented: Ordenanzas y reglamentos (72), Empleo Público (67), Órganos de gobierno (54), Presupuesto (47), Anuncios (29), Ayudas y Subvenciones (9), Urbanismo (8), and Bandos (3). The capture includes non-urbanism material, including employment notices. These are board totals as returned by the source, not a thematic selection.

The general [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) and independent procurement feeds were not added: neither is a dedicated municipal board or municipal issue archive. The municipal website also links to Diputación transparency and other public services; those pages are not presented as notice-board mirrors.

## Planning and other feeds

The [Junta de Andalucía planeamiento consultation](https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf) provides searches for approved plans, general municipal planning (approved and in process), detailed planning, and municipal registers. The [Diputación de Granada planning page](https://ocms21-www.dipgra.es/municipios/asistencia-a-municipios/asistencia/asistencia-urbanistica/planeamiento-urbanistico/) links to that regional consultation and describes planning support; neither supplies a verified, directly extractable ongoing municipal project feed for Vélez de Benaudalla in this review. Therefore `proyectos.enabled` is false. The notice board remains the capture source for published planning notices. `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_velez_de_benaudalla` — 2 tests passed. Tests cover a non-urbanism employment notice and two-page reader pagination with distinct source categories.
- Live runner capture: 289 records, 14 clicks, complete, output preserved under `evidence/`.
