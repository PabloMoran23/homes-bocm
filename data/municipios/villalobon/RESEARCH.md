# Villalobón: research and capture notes

Capture reviewed on 2026-12-06. Municipal identity is INE `34217`, Palencia,
Castilla y León.

## Official notices

The official electronic seat identifies itself as Villalobón's Sede Electrónica
and links its **Tablón de anuncios** at
<https://villalobon.sedelectronica.es/board/>. The live page was fetched
successfully (HTTP 200); it displayed “No se han encontrado elementos”. This is
an explicitly empty Gestiona board response, not an access denial. Its current
result is retained as a complete zero-row source in the combined adapter.

The town's official site describes the urbanism section as its notice board for
municipal urban development and exposes four public archive lists. These are
dedicated municipal notices, so they are combined with the Gestiona result:

| Official list | URL | Listed notices |
| --- | --- | ---: |
| Documentación informativa | <https://villalobon.es/ayuntamiento/urbanismo/?g=10&st=0> | 1 |
| Planeamiento en tramitación: periodo de información pública | <https://villalobon.es/ayuntamiento/urbanismo/?g=10&st=1> | 2 |
| Cerrado | <https://villalobon.es/ayuntamiento/urbanismo/?g=10&st=2> | 3 |
| Licencias y otros actos de intervención en el uso del suelo | <https://villalobon.es/ayuntamiento/urbanismo/?g=20> | 2 |

All four list pages and all eight linked notice pages were fetched. They exposed
eight unique notices total; no additional pagination controls were present in
the lists. The capture has 5 explicitly published dates (2016-08-04 through
2023-10-03), 3 explicit exposure-end dates (2016-08-05 through 2017-10-30), and
10 attachment links. Dates absent from the source remain empty. Original list
labels are retained as `categoria`; no subject filtering is applied. All rows
are emitted as pending classification. The live capture was complete with no
failed pages or loops (`truncated: false`). The evidence capture is in
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The official municipal urbanism index is
<https://villalobon.es/ayuntamiento/urbanismo/>. The seat board being empty
means no general notices were available there at capture time. The combined
capture therefore includes the exposed municipal urbanism archive as the
available official mirror; the source review found no other public general
municipal notice archive. This is a coverage boundary, not a claim that the
separate general provincial gazette or independent procurement profile belongs
to the municipal notice capture. The municipal site links the independent
Perfil del contratante at
<https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&idBp=8ddBMVOEA0mmq21uxhbaVQ%3D%3D>;
it is outside this capture. No general BOP feed was added.

## Planning inventory

The municipal urbanism index links approved plans to the Junta de Castilla y
León's official Archivo de Planeamiento Urbanístico y Ordenación del Territorio
(PLAU), filtered to Villalobón:
<https://servicios.jcyl.es/PlanPublica/lplanes.plau?municipio=3421780001701>.
That dedicated municipal inventory exposed 34 documents on three pages (1–15,
16–30, and 31–34). The adapter followed the two exposed AJAX offsets and
verified all 34 unique records. The inventory includes 32 explicit publication
dates from 1995-11-14 through 2024-07-02 and 34 agreement dates from
1980-01-01 through 2024-06-20. Each record retains the source title, instrument,
publication/acuerdo dates when supplied, PLAU document-list URL, and inventory
URL. No geometry is asserted. The separate project capture is preserved at
`evidence/proyectos.jsonl`; it is not mixed into announcement rows.

## Other scope decisions

- `licencias.enabled` is false: the urbanism intervention archive is captured
  as notices, but no complete public register of granted licences was verified.
- `schedule.enabled` is false; no official execution schedule was found.
- Missing geometry jitter is disabled.
- The general Palencia BOP and separate procurement feed are not part of this
  municipal-board capture. The official seat's empty response and the four
  municipal mirror lists are recorded above.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villalobon`
passes 3 tests. The tests cover an employment notice (a non-urbanism category),
the two exposed PLAU page offsets, explicit dates, and attachments without
inventing a date. A live `municipio.anuncios_runner.update` with
`manifest._output_dir` set to `evidence/` returned `status: ok`, 8 rows, 12
requests counted by the adapter, and `truncated: false`.
