# Mora de Rubielos — INE 44158

Verified public-source capture on 2026-12-06. The capture includes the full
currently exposed Gestiona board and all 25 entries returned by the official
municipal Bando widget. The widget response is capped at 25 without a cursor, so
the combined capture is explicitly partial (`truncated: true`); no older Bando
items are claimed as captured.

## Official publication sources

- [Municipal electronic headquarters](https://moraderubielos.sedelectronica.es/info.0)
  — public HTTP 200. Its home page exposes a “Tablón de anuncios” preview with the
  same two records as the board. The preview is a duplicate view, not a third
  source.
- [Gestiona notice board](https://moraderubielos.sedelectronica.es/board/) —
  public HTTP 200; read using `municipio.gestiona_board.read_board`. The live
  response had two rows and no “Mostrar más” control, so 0 extra pages were
  requested and this board read was complete. No board archive link/control was
  exposed. The “Archivo” item on the sede home is general procedure navigation;
  following it resolves to the procedure catalog, not old notices.
- [Municipal Bando page](https://www.moraderubielos.com/index.php/bando) —
  public HTTP 200. This official page embeds eBando for channel `44400`; its
  published notices are loaded by the embedded public widget from
  `https://widget.ebando.co/widget/bandos/44400?count=25`. The widget JavaScript
  sets the request count to 25, and live requests with larger `count` values
  still returned 25. There is no cursor or archive control in the widget. The
  adapter follows this endpoint read-only, preserves the detail URL, published
  category tags, description, attachment links, and explicit publication and
  modification dates. Its 25-result cap is marked as a coverage gap.
- The municipal [home page](https://www.moraderubielos.com/) links both the
  electronic headquarters and Bando page. Its [Noticias archive](https://www.moraderubielos.com/index.php/noticias)
  is a paginated general news feed (latest listed item dated 2023-05-04 on the
  inspected first page), not a municipal official-notice board; it was not mixed
  into notice capture. The Bando page is the dedicated municipal publication
  widget and is included.
- The comarca [Mora de Rubielos page](https://gudarjavalambre.es/municipios-gj/mora-de-rubielos)
  describes the comarca's local events/news service, rather than a mirror of
  municipal administrative publications; it is not an official-notice source.
- The [BOP Teruel](https://bender.dpteruel.es/DPT/bopt.nsf) and the regional
  [Aragón procurement portal](https://servicios.aragon.es/pcon/pcon-public/)
  are useful separate services. Their general gazette/procurement feeds are
  outside this municipal capture; no incompleteness is assigned for their
  omission.

## Captured results and metadata

Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to the
workspace `evidence/` directory returned `status: ok`, 27 deduplicated notices,
0 Gestiona pagination clicks, and `truncated: true` due to the eBando 25-item
cap. `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the
capture; state records `complete: false`.

- Gestiona: 2 notices. Both include source preview URL, stable document UUID,
  title, expediente, procedure, category, description, and publication date.
  Dates documented on the live page: `2026-11-09` and `2025-04-02`. Example
  notices are “Anuncio para tablón anunciones Ayto. (1)” (subsidy information)
  and “PLAN DE IGUALDAD AYUNTAMIENTO DE MORA DE RUBIELOS”.
- eBando: 25 notices, dates from `2026-08-07` through `2026-12-04`. Available
  source fields are detail URL/ID, title, body/description, publication and
  modification timestamps, tags (preserved as source category), and linked
  attachments. No expediente or procedure is provided by this endpoint.
- IDs use the Gestiona document UUID hash from the shared reader and the stable
  eBando detail ID under a municipality/source prefix. Records remain pending
  classification in the shared pipeline.

## Coverage decisions

No reliable official planning feed or current project inventory was found on
the municipal site or sede; `proyectos.enabled` is false and no planning records
are inferred. No public granted-licence register was verified;
`licencias.enabled` is false. Schedule ingestion is disabled and missing
coordinates are not jittered.

The Bando endpoint may contain older items beyond its 25-entry response. The
official page exposes neither pagination nor an archive, and higher requested
counts returned the same cap, so those older items remain an explicit gap. The
Gestiona board itself had no page beyond its current two rows at capture time.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mora_de_rubielos` — 3 tests passed, including a non-urbanism employment notice, published Bando metadata/attachments, and a multi-page Gestiona response.
- Live shared-reader-plus-widget update: 27 notices written to local evidence;
  no external site was modified.
