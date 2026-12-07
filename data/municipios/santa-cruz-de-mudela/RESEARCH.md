# Santa Cruz de Mudela — INE 13077

## Official notice sources

- [eTablón municipal de Santa Cruz de Mudela](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=043) — dedicated municipal board hosted by Diputación de Ciudad Real, entity `043`. The Ayuntamiento links to this eTablón from its [Tablón de Edictos Digital](https://ayuntamiento.stacruzmudela.org/tablon-de-edictos-digital/) page, which describes it as the public access point for municipal and forwarded public edicts, announcements and calls. The live listing returned HTTP 200 and seven rows; its pager showed no further page. No categories or subject filters are applied.
- [Anuncios Oficiales](https://ayuntamiento.stacruzmudela.org/anuncios-oficiales/) — separately maintained official municipal archive. Its live page returned HTTP 200 and five PDF-linked notices; no next-page control was exposed. All five are included, regardless of subject.

The two lists are read as a union. Each eTablón record retains its source, title, description, origin, original category, document filename, official board URL and any validity dates shown by the board. The eTablón exposes attachment downloads as JSF form POST actions rather than direct links, so the record retains the public board URL and exact PDF filename. The municipal archive exposes direct absolute PDF URLs. Records retain those attachment URLs, and IDs are stable from the eTablón document filename or archive document URL.

The dedicated [Perfil del Contratante](https://ayuntamiento.stacruzmudela.org/) and [BOP de Ciudad Real](https://bop.dipucr.es/) are separate services/publications, not municipal notice-board mirrors; they are not included in this capture. The Ayuntamiento's Bandomovil widget is general municipal communications rather than a notice board and is not treated as an additional official board.

## Live capture and metadata

Captured through `municipio.anuncios_runner.update` on 2026-12-07 at `2026-12-07T02:24:54.963918+00:00` (UTC). The runner returned `status: ok`, 12 rows, zero pagination clicks and `truncated: false`.

- Visited the eTablón listing once: 7 notices. The board listed 3 `Empleo público`, 2 `Otros/Varios`, 1 `Notificación por edictos`, and 1 `Notarías y Registros de la Propiedad` notice. The `origen` and `categoria` values are preserved verbatim.
- Visited the Ayuntamiento's archive page once: 5 notices. The page supplies titles and PDFs, but no category, procedure, or publication date metadata for those entries.
- The eTablón showed a `Vigencia` interval for all seven rows. Both ends are recorded as ISO `fecha_desde` and `fecha_hasta`; these are not relabeled as publication dates. The observed intervals span 2023-12-22 through 2027-12-31. The archive page lists no dates. No publication dates or procedures were inferred.
- The output marks all 12 rows `clase: pendiente` as required by the shared pipeline. `evidence/etablon-page-1.html` and `evidence/anuncios-oficiales-page-1.html` preserve the live listing pages; the evidence directory also contains the seven board PDFs retrieved through its public form action and smaller direct archive PDFs. Every captured notice retains the public source/attachment link.

The official site has an urban-planning navigation section and planning documents, but the reviewed pages do not form a verified structured feed of planning/project cases. Therefore `proyectos.enabled: false`. Licences, schedule and missing-coordinate jitter are also disabled (`false`); no coordinates or dates are synthesized.

## Validation and coverage

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santa_cruz_de_mudela` — 3 tests passed, including a non-urbanism notice, two-page board traversal and the municipal PDF archive parser.
- A live `anuncios_runner.update` wrote 12 notices and a complete state file to the requested `evidence/` directory.
- No site access denial or page failure occurred. The tested board and municipal archive exposed one listing page each. The adapter follows further board pages and archive `rel=next`/next-page links when exposed and marks failed, repeated, or capped pagination as truncated.
