# Irura municipal notice capture

## Official sources

- Municipal notice board (Spanish): <https://www.irura.eus/es/iragarki-taula>
- Same official notice board in Basque: <https://www.irura.eus/eu/iragarki-taula>
- Irura's public employment offers on Gipuzkoa's municipal e-office: <https://udal.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/046?idioma=es>

The two `iragarki-taula` pages are language versions of the same official municipal list. The reader unions localized document links and keeps the Spanish record IDs and original Spanish categories, with the Basque category in `categoria_eu`. The employment list is a dedicated Irura municipal mirror hosted by Gipuzkoa; it links to eight public offer details, which are also read to capture their published metadata and attached documents. The general Gipuzkoa Official Gazette and the independent Basque procurement platform were not treated as municipal board feeds. Gazette documents directly linked from an employment detail remain attachments to that municipal record.

The municipal homepage also links to the electronic office at <https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/home.do?ayto=046&hizkuntza=ES>. Its public menu exposes the employment list above, but no additional general notice board or municipal gazette archive was found there. The board has no visible pagination/archive control; its full displayed list was read. The employment archive lists all eight offers currently exposed, each of which was visited. No access failures or partial-page gaps occurred in the live capture.

## Live capture

`municipio.anuncios_runner.update` completed against `evidence/` with `status: ok`, `rows: 14`, `clicks: 10`, and `truncated: false`. Eleven source pages were read: the Spanish board, its Basque version, the employment index, and eight employment detail pages. The resulting 14 IDs are unique: six board sections and eight employment offers. The six board sections had nine attached documents after unioning language-specific links; employment records had 79 attached document/process links in total.

The board shows these titles and source categories: “Uso de locales bajos” / “Aprobación inicial”; “Viviendas Tasadas Municipales (VTM)” / “Aprobación inicial”; “Plenoil” / “Proyecto” and “Planos”; “Cecosa hipermercados” / “Información pública de permiso de actividad” and “Proyecto”; “REGULAR EL USO DE LOCALES MUNICIPALES EN IRURA” / “Aurrekontsulta”; and “Bestelakoak” / “BOG modelo de anuncio”. All are retained without subject filtering. The employment mirror exposes six stabilization offers (`OP01/2022` through `OP06/2022`), `OP02/2025` (“Concurso oposición - Oficial C2”), and `OP01/2026` (“Contratación de monitores/as para las Colonias abiertas”). Their detail text, expediente codes, and linked documents are included.

The board does not publish notice dates or end dates in the captured list, so those fields remain empty; file upload query timestamps were not treated as publication dates. Employment detail pages contain dates for individual gazette publications and process stages; these remain in the source description in ISO form, while overall publication and end dates are left empty because the pages do not label a single date with those meanings. No coordinates are provided or inferred.

Raw HTML evidence for both board languages, the employment index, and all eight offer details is preserved in `evidence/`; the live JSONL and runner state are alongside it. The capture has no known partial coverage within the public lists inspected.

## Other project feeds and settings

The municipal notice board contains individual urban-planning and activity-permit items, but no reliable continuous planning inventory/feed was found. `proyectos.enabled` is therefore false, with that coverage reason recorded in the manifest. No public register of granted licences was verified. The requested schedule capture stays disabled, and missing-location jitter stays disabled.
