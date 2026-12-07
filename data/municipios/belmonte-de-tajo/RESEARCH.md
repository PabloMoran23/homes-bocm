# Belmonte de Tajo — INE 28019

## Official sources and scope

- [Official municipal notice board](https://belmontedetajo.sedelectronica.es/board/) —
  Gestiona. Read with the shared `municipio.gestiona_board.read_board` reader,
  including all `Mostrar más` pages, without subject, category or date filters.
- [Official municipal Bandos Municipales archive](https://www.belmontedetajo.es/index.php/tu-ayuntamiento/bandos-municipales) —
  dedicated list titled “Bandos e Informas Año 2024”. The adapter unions each
  linked municipal notice with the live board, removing repeated source URLs and
  matching same-title, same-publication-date mirrors.
- [Official municipal procedure page](https://www.belmontedetajo.es/index.php/tramites-administrativos) —
  confirms the municipal site’s “Tablón de Anuncios” link points to the Gestiona
  sede. It also exposes a separate profile-of-contractor link; that procurement
  service is not treated as an announcement list.
- [Municipal ordinances page](https://www.belmontedetajo.es/index.php/tu-ayuntamiento/ordenanzas-municipales) —
  a reference list of adopted ordinances, with links to the general BOCM. It is not
  a separate notice-board feed or a dedicated municipal BOCM archive. The general
  BOCM and procurement feeds are outside this capture; notices mirrored on the
  municipal board or bandos archive are included.

The municipal homepage also links to ordinances, budgets, minutes and bandos. The
ordinances page lists standing texts, and the minutes and budget pages are not
notice-board inventories. No separate planning-project feed was found; therefore
`proyectos.enabled` is false. No public granted-licence register was verified.

## Live capture

Captured 2026-12-06 through `municipio.anuncios_runner.update`, with
`manifest._output_dir` set to the supplied `evidence/` directory. The run returned
`status: ok`, 36 rows and `truncated: true`; all rows remain `clase: pendiente`.

- Gestiona: 31 notices across the initial `/board/` page and three successful
  “Mostrar más” AJAX requests. The shared reader reported the board complete
  (`truncated: false`). Every notice had an explicit publication date, source
  category and procedure; expediente values were also present. The original
  categories included Anuncios (14), Empleo Público (11), Órganos de gobierno (5)
  and Bandos (1). Published dates ranged from 2024-12-30 to 2026-12-04.
- Bandos archive: 5 listed entries, all retained. Four linked detail pages returned
  HTTP 200 and exposed their own publication dates: 2024-02-12, 2024-02-14,
  2024-03-24 and 2024-03-27. The “Limpieza de solares, parcelas y terreno sin
  urbanizar” list entry’s official detail URL returned HTTP 404. Its index title and
  URL are retained, dates and description remain empty, and the capture is marked
  incomplete. No alternative document for that item was exposed by the archive.
- Combined documented date range: 2024-02-12 to 2026-12-04. Missing dates are left
  empty. The live board records source URLs, titles, dates, expediente, category,
  procedure and description where supplied; archive records preserve the listing
  URL and detail URL, source date and description where available.

The live evidence is in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. The state records 36 rows, eight successful
pagination/archive fetches after the initial page, and `complete: false` because
of the one HTTP 404 archive detail page. The board pagination itself completed.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_belmonte_de_tajo`
  — 2 tests passed. They verify a non-urbanism notice, multi-page Gestiona reading,
  explicit date normalization and extraction of all official archive article links.
- Live `anuncios_runner.update` — 36 notices captured; the board yielded notices
  and completed. Archive coverage remains partial because of the one stale link.
- No writes to external sites, deployment, GitHub or databases were performed.
