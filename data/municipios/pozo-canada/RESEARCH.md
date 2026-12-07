# Pozo Cañada municipal source research

## Official notices

- Municipal electronic office: <https://pozocanada.sedipualba.es/>
- Official electronic notice board and archive: <https://pozocanada.sedipualba.es/tablondeanuncios/default.aspx>
- The office home links to the board as “Tablón de Anuncios Electrónico”. The board offers “Anuncios publicados”, an official RSS link at <https://pozocanada.sedipualba.es/tablondeanuncios/tablon_rss.aspx>, and a public, numbered archive selector. RSS is a convenience feed; the numbered board is the capture source because it exposes all current/archive pages with document-level records.
- The board's detail records are at `https://pozocanada.sedipualba.es/tablondeanuncios/anuncio.aspx?id={numeric notice code}`. Public attachments are linked from each record under `https://pozocanada.sedipualba.es/tablondeanuncios/documento.aspx`.
- The municipal office home also links to the national procurement profile. That separate procurement service is outside this municipal-board capture. The Diputación de Albacete BOP is a general provincial gazette, not a dedicated Pozo Cañada issue archive, so it is not included as a municipal board source.

The Sedipualba list is paginated with an ASP.NET dropdown postback, not a `?page=` URL. The adapter follows each page option, deduplicates by the stable numeric notice code, then reads the public detail record for available publication metadata and files. It does not filter by subject, category or date. The source does not expose a distinct category or procedure field in the records reviewed; those fields are not synthesized. Document captions, original notice titles, board date ranges, notice codes, publication seals and attachment URLs are retained where present.

## Live capture and evidence

Live capture was run with the shared `municipio.anuncios_runner.update`; its output directory and adapter evidence directory both pointed to `evidence/`.

- Captured: 2026-12-06.
- Board pages: all 6 advertised pages visited (5 postbacks), from the latest notices through the oldest available archive page.
- Notices: 164 unique public records; runner state reports `complete: true` and 164 pending-classification rows.
- Explicit publication dates: all 164 rows have the board's first date and detail publication seal. The documented dates span 2016-10-07 through 2026-11-20.
- Board end dates: 128 rows; the remaining 36 have no end date shown.
- Attachments: 160 records expose one or more public attachment links; 4 expose none.
- Explicit publication seal timestamps: 164. The source includes announcement code for all rows; no consistently labeled expediente field or separate category/procedure value was exposed.
- Evidence preserved under `evidence/`: six raw board HTML pages, each individual notice detail HTML page, `capture.json`, `anuncios.jsonl` and `anuncios_state.json`.
- No list or detail pages failed in this capture; no cap or repeated-page condition was reached.

## Planning and related municipal pages

- The municipal transparency page “Programación y planificación” is <https://xn--pozocaada-q6a.es/7190-2/>. It lists a 2023 annual regulatory plan, local action plan, Agenda 2030, municipal emergency plan, equality plan and strategic subsidy plan, but does not expose a dated, paginated inventory of planning applications or live planning notices.
- The council site also links to its ordinances and the Junta's planning portal. The Junta publishes official general planning and urbanism agreement sources, including <https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal-cloned> and <https://urbanismo.castillalamancha.es/acuerdos-expedientes>. They are regional, cross-municipal sources and no complete Pozo Cañada-specific feed was verified for the normal project output. Individual Pozo Cañada references can appear there, but do not constitute a complete municipal feed.
- The municipal board captures notices about planning when published there, along with every other subject. `proyectos.enabled` is therefore false because a separate reliable municipal planning feed was not verified. `licencias.enabled` and `schedule.enabled` remain false; missing geocode jitter is disabled.

The municipal WordPress site was reachable through its public planning page during research. The planning page was only a static list of plans, not an announcement archive. The main municipal website may apply an access challenge on some routes; the official Sedipualba board remained publicly readable and is the authoritative announcement source.
