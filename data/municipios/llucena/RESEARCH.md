# Llucena / Lucena del Cid — capture research

## Official sources reviewed

- Electronic notice board: <https://lucenadelcid.sedelectronica.es/board/>. The municipality's official electronic sede (Gestiona; the sede links the same `/board` list as “Tablón de anuncios”). Live HTTP 200 on 2026-12-06. This is the captured source and the manifest fixes this official URL. The board exposed one active row and no “Mostrar más” pager in this capture; the shared reader completed the list with 0 pagination clicks. No separate board archive control or historical list was exposed from the board page. The board is an active-exposure list, so this capture does not claim historical notices.
- Municipal website: <https://www.lucenadelcid.es/>. HTTP 200. Its “Noticias” sections and news archive at <https://www.lucenadelcid.es/noticias> are municipal communications, but not identified as an official notice board or a dedicated gazette mirror. They were reviewed as discovery leads and not mixed into the administrative notice feed. The site also links the official electronic sede and a contractor profile; that procurement service is a separate feed and outside this municipal-board capture.
- Sede homepage/index: <https://lucenadelcid.sedelectronica.es/info.0>. It identifies the Tablón de anuncios and displays the same latest public row. The `/` redirect loop observed during direct HTTP verification was avoided by using the working `/info.0` and `/board/` pages. It exposed no second notice list or archive URL.
- The general provincial gazette is not a dedicated Llucena municipal mirror, so it is outside this capture. No dedicated Llucena gazette archive hosted by the Diputación was discovered.

## Live result and coverage

The mandated `municipio.anuncios_runner.update` run wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` on 2026-12-06. Result: `status=ok`, 1 row, 0 clicks, `truncated=false`, `complete=true`. The source page was visited once by the shared reader. The captured entry is:

- Title: `Anuncio`; original category: `Anuncios`; procedure: `Información y Promoción Turística`; expediente `813/2026`; description `Anuncio Plan Estrategico de Turismo`; publication date `2026-12-03`; document ID `2a79066f-cba1-4dad-a459-23adb8a83237`.
- Public source document: <https://lucenadelcid.sedelectronica.es/preview-document/2a79066f-cba1-4dad-a459-23adb8a83237>.

The record is pending classification as required. The source page and captured JSONL are retained under the job's `evidence/` directory. There were no failed pages, page caps, loops, or other partial-list signals in this live run. This completeness statement applies to the exposed active board only, not to the unrelated general BOP or procurement profile.

## Planning coverage

The official site currently links a municipal PDF titled “Homologación Global Modificativa del Planeamiento Urbanístico”, available at <https://www.lucenadelcid.es/sites/L01120727/files/2023-11/03%20Ordenanzas%20Homologacion%20Lucena%20abr%202008_0.pdf>. This is a static planning instrument (the document identifies its 2008 planning content), not a reliable feed of current planning projects, updates, or notices. The official homepage, sitemap, sede sections and searched municipal pages did not expose a current planning inventory. Therefore `proyectos.enabled=false`; this is limited planning-feed coverage, not a claim that the municipality has no planning instruments. Licences and schedules remain disabled and missing-coordinate jitter remains false.

## Deterministic validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_llucena` passes 2 tests. The tests retain a non-urbanism announcement and exercise two-page Gestiona pagination without category filtering.
