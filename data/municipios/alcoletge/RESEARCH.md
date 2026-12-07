# Alcoletge municipal sources

## Official notices

The capture unions two official municipal notice sources and removes duplicate stable IDs:

- Current official notice board: <https://alcoletge.eadministracio.cat/board/>. The board is Gestiona/Wicket; its shared reader follows “Mostrar más” until the source reports the end or marks an incomplete traversal. No topic, category, or date filters are applied.
- Municipal historical notice archive, “Edictes”: <https://www.alcoletge.cat/ajuntament/edictes>. This is a dedicated municipal archive, not merely a link directory to a separate gazette: the listing publishes official municipal edict documents, so all PDF document links are included. The site is hosted on the Diputació de Lleida's platform but is specific to Alcoletge. The current archive listing contains 18 unique document links after URL deduplication; document titles and public PDF/view URLs are retained. The listing does not expose publication dates, expedientes, or categories beyond their “Edicte” heading, so those fields are left blank. Original PDF documents may contain further details not indexed in the listing.

The archive link is the Plone list itself, without a separate pagination control or exposed next-page link. The primary Gestiona board is independently traversed through its Wicket paging control. A fetch or parse gap in the Edictes listing makes the union `truncated=true`; an inaccessible archive does not discard successfully read current-board rows. The general BOP Lleida issues and independent procurement service are not dedicated municipal-board mirrors and are excluded; they are useful for broader searches but do not indicate missing board coverage.

## Live capture

Ran `municipio.anuncios_runner.update` with the Alcoletge manifest and `_output_dir=Path("evidence")` against both public sources. Capture artifacts are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- The Gestiona board returned 11 current notices on its first page; there was no “Mostrar más” control, so 0 additional board pages were visited. Explicit publication dates are available for all 11, spanning 2026-11-06 to 2026-12-03. The current list covers employment, budget, fiscal, elections, planning and general notice topics. Available source metadata includes document UUIDs and preview URLs, title, expediente, procedure, category, description, and publication date where provided.
- The Edictes archive page returned 18 linked official documents; 1 archive page was visited. Its list does not expose document dates. The reader retains the titles and individual PDF/view URLs without inferring dates from filenames.
- The live `update` result was `status=ok`, 29 rows total (11 current board notices plus 18 archive documents), 1 additional source page visited, and `truncated=false`; `anuncios_state.json` records `complete=true`. Stable IDs include the Gestiona host/document UUID or the archive URL identity.
- An intermediate Gestiona page fetch failure retains already parsed rows and sets `truncated=true`; the regression test covers this contract. A failed Edictes fetch likewise preserves the current-board rows and marks the union incomplete.

## Planning and other feeds

- Official transparency page for planning: <https://seu-e.cat/ca/web/alcoletge/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic>. It links to the Generalitat's RPUC and MUC planning references.
- Municipal urban-planning expediente inventory: <https://www.alcoletge.cat/ajuntament/informacio-urbanistica/expedients-urbanistics>. The enabled project adapter captures this official list; records have no invented coordinates or dates and are not marked publication-ready. The Generalitat RPUC/MUC references provide reliable planning material, including the in-force POUM, so normal project output remains enabled.
- No reliable public licence register was verified. Licences and schedule remain disabled, and missing-coordinate jitter remains off.
