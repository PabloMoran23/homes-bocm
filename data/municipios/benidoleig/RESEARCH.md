# Benidoleig municipal capture research

## Official sources inspected

- [Official Gestiona notice board](https://benidoleig.sedelectronica.es/board/): active public notice list. The town hall website links here as “Tablón de Anuncios”. Capture uses the shared `municipio.gestiona_board.read_board` reader, including its Wicket “Mostrar más” pagination.
- [Municipal “Tablón de Anuncios” archive](https://www.benidoleig.es/category/noticias/tablon-de-anuncios/): dedicated WordPress category archive, linked from the official website. All archive pages and each linked post are read, without filtering by title, subject, category, or date. Per-post pages provide their published date, categories, text, and attached official files.
- [Official municipal website](https://www.benidoleig.es/): navigation links to the electronic board, the dedicated notice archive, the [Normas subsidiarias](https://www.benidoleig.es/el-ayuntamiento/normas-subsidiarias/), [ordinances](https://www.benidoleig.es/el-ayuntamiento/ordenanzas/), and the [contractor profile](https://contrataciondelestado.es/). The separate national procurement service is useful context but is outside this municipal notice capture.
- [Generalitat Valenciana municipal planning detail](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/30): this is a forest-prevention planning page; it does not provide a municipal urban-planning project feed. The municipality publishes static planning documents, including [Normas Subsidiarias](https://www.benidoleig.es/el-ayuntamiento/normas-subsidiarias/), but no reliable list of current planning projects or applications was found. Consequently `proyectos.enabled` is false. No unrelated provincial BOP feed is captured.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-06.

- Result: `status=ok`, 80 unique notices, `truncated=false`, `complete=true`.
- Feeds: one Gestiona board and one municipal archive, deduplicated by stable source-specific IDs. The board yielded 1 notice. The archive yielded 79 posts.
- Pages visited: 1 Gestiona board page (no “Mostrar más” clicks), 9 archive pages, and 79 linked post pages: 89 HTTP page reads total. Runner `clicks=88` counts archive and post requests plus Gestiona pagination clicks; the initial board request is not counted.
- Dates: every captured row has an explicit published date. The archive dates range from 2025-03-27 through 2026-12-03; the board row is dated 2025-05-27. Dates are normalized as `YYYY-MM-DD`.
- Metadata: municipal posts retain their published categories and post text. 75 of the 79 archive posts expose attachment links. The Gestiona row includes its published category, procedure, description, expediente, document URL, and publication date. Other archive posts do not expose a procedure or expediente field in the pages inspected, so those remain absent.
- Coverage gaps: none observed in this read. Both feeds responded, all nine archive pages were traversed, every linked post page was read, and the archive pagination ended without a repeated page or error. This records the state at capture time; the town hall may publish further notices later.

Live artifacts are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
