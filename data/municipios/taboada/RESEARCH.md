# Taboada municipal sources

## Notice sources reviewed

### Official electronic notice board

- Board URL: <https://taboada.sedelectronica.gal/>
- The official sede's indexed home page identifies a **Taboleiro de anuncios** and displays notices across subjects (for example employment and an initial approval of regulations). It exposes a **Máis publicacións** control, so the list can continue beyond the initially displayed items. Those indexed pages are verifiable at <https://taboada.sedelectronica.gal/> and <https://taboada.sedelectronica.gal/info.0>.
- A live read on 2026-12-06 could not load the board. The web server returns a redirect cycle: `/` → `/info` → `/info.0` → `/info.0`. No board page was successfully visited and no board rows could be captured. The direct access trace is preserved in `evidence/sede-redirects.headers`; the partial response body is `evidence/sede-body.partial`.
- This source remains a coverage gap. `read_anuncios` marks the union truncated when the sede cannot be read, even if the separate municipal mirror succeeds.

### Municipal “Bandos” archive

- The official council home page at <http://www.concellotaboada.es/portal_localweb/p_89_principal_ayto_taboada.jsp?codResi=5&language=gl> links to “Bandos”, a dedicated notice list at <http://www.concellotaboada.es/portal_localweb/p_93_contenedor_ayto_taboada.jsp?seccion=s_fdes_d4_v1.jsp&codbusqueda=1019&language=gl&layout=p_93_contenedor_ayto_taboada.jsp&codAdirecto=309&codResi=5>.
- One page loaded successfully. It exposes two PDF notices and no pagination or “more” control:
  - “AXUDAS AOS PLANS DE REESTRUCTURACION E RECONVERSION DO VIÑEDO EN GALICIA” — signed in Taboada on 2011-03-17; [PDF](http://www.concellotaboada.es/portal_localweb/RecursosWeb/DOCUMENTOS/5/0_1209_1.pdf).
  - “BANDO PROGRAMA DE TURISMO SOCIAL” — signed in Taboada on 2011-03-21; [PDF](http://www.concellotaboada.es/portal_localweb/RecursosWeb/DOCUMENTOS/5/0_1208_1.pdf).
- The page itself provides no publication dates, category fields, or procedure fields. The two dates above are explicit signature dates from the PDFs and are stored as `fecha_documento`; no publication date is inferred. The source page and documents are retained in `evidence/taboada-bandos.html`, `evidence/bando-vinedo.pdf`, and `evidence/bando-turismo-social.pdf`.

## Live capture and completeness

- The requested `municipio.anuncios_runner.update` run wrote to `evidence/`. It returned `status=ok`, 2 rows, `clicks=0`, `truncated=true`; `anuncios_state.json` has `complete=false`. Both captured rows remain pending classification.
- Successful source pages: 1 municipal Bandos page. Primary sede pages: 0 successfully loaded (redirect cycle). Linked notice documents: 2 PDFs. The sede search-indexed content shows additional current notices and “Máis publicacións”; these are not represented in the two-row fallback capture.
- The Bandos list's two PDF links are the full list exposed on that page at capture time. The primary notice board remains inaccessible, so the municipal capture is **incomplete and blocked pending a readable sede board or a verified official replacement**.
- The general BOP de Lugo is not included: it is a provincial gazette, not a dedicated Taboada issue archive or board. General procurement services are likewise outside this municipal notice capture. The municipal portal's general news feed was reviewed as a link source but is not a dedicated notice board.

## Planning and other feeds

- No reliable, current official planning/project feed was verified on the municipal home page or its linked sections. Its general news list is not a planning inventory, so `proyectos.enabled=false`.
- `licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false` are retained as required. The manifest uses INE code `27060`, province Lugo, and autonomous community Galicia.

## Validation

- Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_taboada` — 2 tests passed, including a non-urbanism notice and two-page pagination/deduplication.
- Live runner output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
