# El Puente del Arzobispo — INE 45138

Research and live capture performed 2026-12-06. Scope is all public municipal
notices; the adapter applies no topic, category, or date filters.

## Sources checked

- Municipal ordinance published in the official [Boletín Oficial de la Provincia
  de Toledo](https://bop.diputoledo.es/webEbop/DocGet?id=21075726%3B0&insert_number=3778&insert_year=2021#page=2)
  identifies `https://puente.toledo.gob.es` as the municipal Sede Electrónica.
  During verification, DNS resolution failed for that host, including `/` and
  the conventional `/board/` route. The formal electronic notice board therefore
  could not be read or verified. This is a known coverage gap, not an empty-board
  result.
- The available municipal-specific public archive is [Puente del Arzobispo
  Informa](https://www.bandomovil.com/web.php?municipio=puentedelarzobispo),
  hosted by Bandomovil. It has municipality-specific publication pages and
  categories, including employment notices; article text identifies the
  Ayuntamiento as publisher. The adapter captures the entire public archive as
  an official municipal communication source. Since the designated sede is
  unreachable, this source does not establish that the formal edict board has
  also been exhaustively covered.
- The municipal site's older `puentedelarzobispo.com` hostname returned a TLS
  hostname-certificate mismatch. No public edict board was verified there.
- The general BOP is a separate provincial gazette, not a dedicated municipal
  board or issue archive, so it is not mixed into this capture. The Diputación's
  general procurement service is also outside this municipal capture.

## Capture and metadata

`portal.adapter` uses the municipality-specific Bandomovil archive reader. The
live run through `municipio.anuncios_runner.update` wrote
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json` in the supplied
evidence directory.

- Archive list pages visited: 1–8 contained notices; page 9 returned the empty
  end-of-archive list. Eight later pages were fetched after page 1 (`clicks: 8`).
- Each of the 182 unique article pages was also visited to retrieve full text and
  any attachments. Total successful public pages: 191 (9 archive pages plus 182
  article pages).
- Captured: 182 notices. Category counts: Info General 123, Sanidad 23, Empleo
  13, Medio Ambiente 10, Deporte 8, Cultura 5. All categories are retained.
- Explicit publication dates are available for 181 records, from 2024-09-23
  through 2026-12-04. One current item said “Publicado hoy” without an absolute
  date; its `fecha_publicacion` is left empty rather than inferred from capture
  time. No end dates, expediente numbers, or procedure names were supplied as
  structured source metadata.
- 57 records have one or more attachment links. IDs include the municipality,
  source, and stable article identifier.
- Public archive pagination terminated normally, with no repeated pages, page
  cap, or failed article requests. The adapter nevertheless sets
  `truncated: true` because the official sede board remains inaccessible. This
  prevents treating the Bandomovil channel as proof of full legal-board coverage.

## Planning and other feeds

No reliable current municipal planning/project inventory or feed was verified.
The older planning references visible in general provincial gazette search
results do not constitute a current municipal project feed. Accordingly,
`proyectos.enabled` is false. `licencias.enabled` and `schedule.enabled` are
also false; missing geocodes are not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_el_puente_del_arzobispo`: 2 tests passed. Tests
  cover a non-urbanism employment notice, explicit dates, image attachment URLs,
  and pagination across pages 1 and 2 through the terminal page.
- Live `anuncios_runner.update`: `status: ok`, 182 rows, 8 later pages, and all
  new records marked `pendiente`. Capture state records `complete: false` to
  reflect the unavailable formal sede board.
