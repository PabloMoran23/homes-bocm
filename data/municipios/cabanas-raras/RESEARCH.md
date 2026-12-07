# Cabañas Raras — INE 24027

## Notice sources and capture

The official electronic sede is `https://cabanasraras.sedelectronica.es/` and
identifies Gestiona in its published notices. The canonical municipal board is
`https://cabanasraras.sedelectronica.es/board/`. The public sede home page at
`https://cabanasraras.sedelectronica.es/info.0` exposes a “Tablón de anuncios”
teaser; the link goes to that same board. No separate official municipal mirror
or public board archive was found in the board or sede navigation reviewed. The
shared Gestiona reader follows its Wicket “Mostrar más” pagination, without
keyword, category, or date filtering.

Live read: **37 notices**, 4 pages total (initial listing plus 3 “Mostrar más”
requests), `truncated: false`. The public board returned notices dated
2025-12-09 through 2026-12-03. It exposed title, publication date, expediente,
original procedure, original category, description and official document preview
URL where present. The records cover mixed subjects, including employment,
tax/collection, elections, council bodies, grants and procurement references;
all 37 were retained. No expiry dates or separate attachment URLs were exposed
in the board rows. The UUID preview-document URL is retained as the official
document link.

The municipal website `https://cabanasraras.org/home` links to “Normativa
municipal”; the sede also links to the adopted “Normas Urbanísticas Municipales”.
The Junta de Castilla y León's PLAU (`https://servicios.jcyl.es/PlanPublica/`)
is a planning-document archive. The reviewed sources do not expose a reliable
ongoing municipal project feed or current project inventory, so
`proyectos.enabled: false`. The planning rules are a static adopted instrument,
not an active project list. No public register of granted licences was found;
`licencias.enabled: false`.

Useful official gazette links exposed by the sede are the general León BOP
(`https://bop.dipuleon.es/`), BOCYL (`https://bocyl.jcyl.es/`) and BOE
(`https://www.boe.es/`). The BOP is a general provincial gazette, not a
dedicated Cabañas Raras municipal issue archive, so it is not included in this
municipal-board capture. Independent procurement publication is also outside
the board scope.

## Validation and evidence

`python -m unittest municipio.test_cabanas_raras` exercises the shared reader
contract, a non-urbanism notice and two-page pagination. A live local capture
was written using `municipio.anuncios_runner.update` with the manifest output
directory set to `evidence/`; see `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`.

The capture is a public read-only snapshot. No dates are inferred from crawl
time, and no coordinates are emitted. `schedule.enabled` and
`geocode.jitter_missing` are false.
