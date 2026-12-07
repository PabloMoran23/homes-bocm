# Riópar — municipal notices research

## Official sources checked

- Municipal electronic sede, which links to the electronic notice board and procurement profile: https://riopar.sedipualba.es/
- Public notice list: https://riopar.sedipualba.es/tablondeanuncios/default.aspx
- Official notice RSS feed: https://riopar.sedipualba.es/tablondeanuncios/tablon_rss.aspx
- Example notice detail and documents: https://riopar.sedipualba.es/tablondeanuncios/anuncio.aspx?id=71772
- Municipal planning and ordinances documents: https://riopar.es/normativa-municipal/

The capture reads the full visible municipal list and the official RSS feed, deduplicating on the stable Sedipualba notice identifier. It follows any `Siguiente` link exposed by the list. Notice detail pages are read to preserve the published body, notice code and all document links. These sources expose no category or procedure field on the checked notices, so those fields are not fabricated. The board's area selector offers “Todas las áreas” by default; no area filter is applied.

The list also links to the general Perfil de Contratante at https://contrataciondelestado.es/ and the provincial BOP is a separate gazette. Neither is included because it is not a dedicated Riópar board or issue archive. No separate official Riópar mirror was located. The sede has a public RSS feed but no historical archive listing or page control was exposed during the capture. The `pub=false` route is for publication certificates, not a browsable public archive. Thus the capture covers current public notices and the RSS items available at capture time, not past notices no longer exposed by the board.

The municipal site publishes a Plan de Ordenación Municipal document set at https://riopar.es/normativa-municipal/, but the linked plan text states that Riópar had no approved municipal planning instrument and that provincial subsidiary rules remained applicable. That document library is not a verified live feed of active planning proceedings, so `proyectos.enabled` remains false. Licenses and schedule capture are disabled. The site also has ordinary municipal planning rules documents; these are not treated as notice items unless present on the official board/RSS.

## Live capture

Run on 2026-12-06 using `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.

- Listing: 1 page visited; no next-page control was present.
- RSS: 1 feed fetched; its union with the listing yielded no duplicate records.
- Details: 3 notice detail pages fetched successfully.
- Result: 3 notices, `truncated=false`, capture state `complete=true`.
- Dates explicitly shown on the board (publication — exposure end):
  - `2026-07-24` — `2026-12-31`, “Dejar sin efecto el expediente de enajenación de solar en Riópar Viejo”.
  - `2026-03-20` — `2026-12-31`, “Aprobación definitiva del Presupuesto General de 2026”.
  - `2026-01-09` — `2026-12-31`, “Bases de selección de alumnos-trabajadores del Taller+ \"Riópar rehabilita para el emprendimiento\"”.
- Details supply notice codes `71772`, `68865`, and `67392`, descriptive text, and 2, 2, and 3 official document links respectively. The board does not label categories or procedures.
- Non-urbanism coverage was confirmed by the budget notice and employment notice; no subject filters are used.

The generated capture is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. Parser tests verify a non-urbanism notice, date parsing, RSS parsing, and simulated pagination/deduplication where a next page is exposed.
