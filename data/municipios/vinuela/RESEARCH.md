# Viñuela (INE 29099)

Research and live capture completed 2026-12-06. The municipal announcement source
is the public Gestiona sede. The normal project output is enabled for the verified
official Junta de Andalucía environmental-planning record described below; that
feed coverage is deliberately limited to the PBOM environmental-resolution record
and does not claim to be a complete municipal project inventory. Licences and
schedule remain disabled. Missing geometry is not inferred.

## Municipal notices

- [Official electronic sede landing page](https://lavinuela.sedelectronica.es/info.0)
  — HTTP 200. Its “Tablón de anuncios” area links to current publications and
  “Más publicaciones”. The landing page presents a subset; capture uses the full
  public board.
- [Official electronic notice board](https://lavinuela.sedelectronica.es/board/)
  — HTTP 200, Gestiona board, one page visited. The live reader returned 8
  notices, 0 “Mostrar más” clicks, `truncated: false`; no separate public archive
  or additional board pages were exposed by this page. IDs are stable Gestiona
  IDs keyed by the official sede host and document UUID.
- [First notice document preview](https://lavinuela.sedelectronica.es/preview-document/733569cb-51d7-4d92-b9a3-0aa5e27398a5)
  — one example of the document URL linked from each board record. The preview
  page exposes the official PDF through its “Descargar una copia” link/embedded
  preview. The shared reader preserves the preview URL in each captured record.
- The municipal web host [www.lavinuela.es](https://www.lavinuela.es/) returned
  HTTP 202 with an empty body to a public read-only request. The official sede
  and its board were accessible and provide the formal municipal publication
  source; no distinct notice board or archive on that web host could be verified.
- The [BOP Málaga](https://www.bopmalaga.es/) is a general provincial gazette,
  and the sede links the [State procurement platform](https://contrataciondelestado.es/)
  as the contracting profile. They are useful cross-checks, but neither is a
  dedicated Viñuela notice-board mirror or municipal issue archive, so neither is
  merged into this capture.

### Live board snapshot

`municipio.anuncios_runner.update` wrote `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json` using the required local environment and this
manifest. Result: 8 rows, complete, no failed pages or page cap. The source
provided an official preview URL, title, expediente, procedure, category,
description and publication date for every row. It did not provide an end date.
All 8 source categories were “Anuncios”. Five expediente values were present:
651/2026, 695/2026, 94/2026, 417/2024 and 365/2026. The explicit publication
dates span 2026-10-20 through 2026-12-04:

| Fecha | Título publicado |
| --- | --- |
| 2026-12-04 | ANUNCIO PUBLICACION PUNTUACION PRIMER EJERCICIO TAG |
| 2026-12-04 | Plantilla correccion Primer Ejercicio |
| 2026-11-27 | Edicto Publicado Electricista |
| 2026-11-19 | 099-VIÑUELA |
| 2026-11-19 | Publicación BOPMA |
| 2026-11-11 | EDICTO |
| 2026-10-20 | Acuerdo Pleno Adhesion TARC-DIPMA |
| 2026-10-20 | convenio_de_adhesion_del_ayuntamiento_de_la_vinuel |

The capture retains the original “Procedimiento Genérico” values, except the
election notice (“Elecciones”), and sets all records to pending classification.
The mix demonstrates the unfiltered scope: employment notices, election
information, a tax-collection notice, a property edict and a governance agreement
are all retained. No keyword, subject, category or date filter is applied.

## Planning project source

- [Junta de Andalucía strategic environmental assessment resolution register](https://www.juntadeandalucia.es/medioambiente/daepu/resolucions)
  — official planning-related resolution list.
- [Viñuela PBOM resolution detail](https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/51380)
  — HTTP 200. It identifies “PLAN BÁSICO DE ORDENACIÓN MUNICIPAL DE LA
  VIÑUELA”, municipality Viñuela, case `EA/MA/16/25`, record type “Admisión/
  Inadmisión Trámite”, and resolution date 2025-10-28. An official document link
  is preserved on the project record. The parser rejects the page if these
  identity fields disappear or change. No project geometry is published there;
  the output is not marked publication-ready.
- The Junta register is a verified source for this planning/environmental
  resolution, but not a full inventory of municipal projects. The enabled
  project capture therefore makes only this bounded record claim.

## Validation and limits

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m
unittest municipio.test_vinuela` passed 3 tests. They cover a non-urbanism
announcement, a two-page Wicket response, and parsing the official project
record's explicit resolution date and document link. The live announcement
snapshot is complete for the public board page as exposed on 2026-12-06. The
separate municipal web host's empty 202 response is documented above; no
additional official notice source could be verified there.
