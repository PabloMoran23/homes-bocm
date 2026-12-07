# Riotorto (27054) — municipal source research

## Announcement capture

Official sources read without authentication on 2026-12-06:

- [Electronic notice board](https://riotorto.sedelectronica.gal/board/): esPublico/Gestiona. The shared `read_board` reader returned one exposed notice and found no “Mostrar más” control, so there were no AJAX pagination clicks. Captured notice: “PLAN ANTIFRAUDE”; publication date `2022-08-26`; end date absent; expediente `271/2022`; procedure `Certificados ou Informes`; category `Anuncios`; description `PLAN DE MEDIDAS ANTIFRAUDE`; its preview-document URL is retained.
- [Municipal Documentación Online archive](https://concelloderiotorto.gal/gl/documentacion): an official, public Drupal archive with the categories Subvencións / Axudas, Ordenanzas, Emprego, Servizos Sociais, Urbanismo, and Xeral. The unfiltered `All` listing was read through both pages (`page=0` and `page=1`); all 71 rows and their 100 attachment links were captured, without category or date filtering. Category counts: subsidies 6, ordinances 26, employment 21, social services 1, urbanism 1, general 16. The dated application-end labels were retained as `2026-10-09` and `2026-05-18`. The archive does not publish per-row publication dates, descriptions, procedures, or expediente values; month/year directory names were not treated as publication dates.

Live `municipio.anuncios_runner.update` result: `status=ok`, 72 deduplicated notices, `truncated=false`, complete state true. It visited the board and both archive pages. Output evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; all records are pending classification. The board and archive are both municipal sources. General BOP Lugo issues and the independent procurement profile are separate feeds and are not represented as missing from this capture.

## Planning output

- [SIOTUGA municipal urban-planning register](https://siotuga.xunta.gal/siotuga/urb?lang=es_ES) identifies INE `27054` as Riotorto, with a Plan Básico Municipal approved `2022-08-31` and status “Planeamiento general adaptado a la LSG.”
- The linked [SIOTUGA municipal inventory](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27054) exposes the official public inventory and document API. The adapter read all four exposed planning classes: general, development, historic, and rural-settlement delimitation. It returned five records (one Plan Básico Municipal, one Plan Especial SUND Vilarín-Riotorto, and three historic instruments), with source-approved dates and linked planning files. The fourth class returned no records. No geometry is attached to these records, so project geometry/publication readiness remains false.
- Official [DOG resolution for the Plan Básico Municipal](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/RIOTORTO/documents/28453no001.pdf) records definitive approval and publication. The municipality website’s Urbanismo category currently contains a farm auction document, not a plan inventory; the Xunta register is the verified planning feed used for normal project output.

The capture has no known access, pagination, or page failures. The electronic board currently exposes only one active item; the historical archive and SIOTUGA inventory provide their own available public records as described above.
