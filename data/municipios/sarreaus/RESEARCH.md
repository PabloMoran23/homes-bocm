# Sarreaus: official publications and planning coverage

## Official publication sources

- **Sede electrónica / Gestiona notice board:** [https://concellosarreaus.sedelectronica.gal/board/](https://concellosarreaus.sedelectronica.gal/board/). The live board page returned two rows, both with document preview URLs, publication date, expediente, procedure and original category. The shared `municipio.gestiona_board.read_board` reader parsed both. It found no “Mostrar máis” control, so it visited the board's first page and made zero pagination clicks; the live response appeared complete.
- **Municipal website archive:** [https://concellosarreaus.com/novas/](https://concellosarreaus.com/novas/). The municipal archive is also an official publication source, with the original post categories Bandos, Emprego e oposicións, Novas e noticias, and Subvencións. Its public WordPress API returned all 43 posts on one page (`X-WP-TotalPages: 1`); the archive HTML and API JSON were saved as capture evidence. The adapter does not restrict posts by category, keyword, or date.

The two sources yielded **45 notices** in the live capture on **2026-12-06**: 2 from the sede board and 43 from the municipal archive. All had a documented publication date, spanning **2016-07-06 through 2026-12-04**. Source categories were preserved: 19 Emprego e oposicións, 15 Novas e noticias, 6 Subvencións, 3 Bandos and 2 Anuncios. The board provided expediente and procedure for both rows. Across the website posts, 37 of 43 had descriptions and 33 posts exposed 37 linked documents or other links. Missing fields are left empty.

## Live capture and evidence

The requested `municipio.anuncios_runner.update` run wrote to `evidence/`. It returned `status=ok`, `rows=45`, `truncated=false`; `anuncios_state.json` records `complete=true`. All 45 rows are marked pending classification. The source snapshots are `evidence/sarreaus-official-board.html`, `evidence/sarreaus-official-news-archive.html`, and `evidence/sarreaus-municipal-archive-page-1.json`, alongside the generated `anuncios.jsonl` and `anuncios_state.json`.

The parser follows advertised WordPress page counts and marks a failed page, page cap, or incomplete read as truncated. The test suite uses a two-page response and confirms that both pages are visited and repeated post IDs are deduplicated. There were no failed pages or other observed gaps in this capture.

## Scope decisions

- The sede also links to [transparency](https://concellosarreaus.sedelectronica.gal/transparency), [the contractor profile service](https://concellosarreaus.sedelectronica.gal/contractor-profile-list), and [Arquivo](https://concellosarreaus.sedelectronica.gal/dossier.1), which is a procedure in the catalogue for requesting archive holdings, not a notice archive. No separate public historical board archive was exposed from the board page. The contractor profile is a separate procurement service; the general [Boletín Oficial de Ourense](https://bop.depourense.es/) is a provincial gazette, not a dedicated Sarreaus municipal board or issue archive. They are useful links but outside this capture.
- The official municipal sources publish individual planning-related notices, but no reliable, distinct planning/project inventory or planning feed was verified. `proyectos.enabled` is therefore false; those notices remain included in the unfiltered announcement capture. Licences and schedule are disabled, and missing-coordinate jitter is false.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sarreaus` passes all three deterministic tests. They cover a non-urbanism subsidy notice, archive pagination and deduplication, and a failed later page marking the capture truncated.
