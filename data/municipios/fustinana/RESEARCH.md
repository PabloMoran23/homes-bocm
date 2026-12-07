# Fustiñana (31108)

## Tablón municipal

The official electronic office identifies itself as Fustiñana and publishes its
**Tablón de Anuncios Electrónico** on Sedipualba. The municipal home page links
to the same board. The current list is
<https://fustinana.sedipualba.es/tablondeanuncios/default.aspx>; it also links
to a public retired-notice archive at
<https://fustinana.sedipualba.es/tablondeanuncios/default.aspx?pub=false> and
to the board's RSS at
<https://fustinana.sedipualba.es/tablondeanuncios/tablon_rss.aspx>.

The archive exposes page choices in a session-bound ASP.NET form. The adapter
discovers those choices and follows all of them. The current list and archive
are unioned by the stable announcement ID. Each notice's public detail page is
also read for its announcement code, exposure date and attached documents. The
board does not provide a per-row category or procedure field in the current or
archive listings or notice details; those values are therefore left absent.
The area selector is only a list filter and is not used to filter captured
notices.

### Live capture

On 2026-12-06, `municipio.anuncios_runner.update` ran with
`manifest._output_dir` set to this job's `evidence/` directory. The capture
visited the current list (1 page), all 9 archive pages (including page 1), and
253 notice detail pages. It produced 253 unique notices, with 253 explicit
publication dates and 253 explicit end dates, all normalized to ISO format;
505 distinct attachment links were exposed. Publication dates range from
2024-06-12 through 2026-11-19: 54 notices in 2024, 97 in 2025 and 102 in 2026.
All records are marked `pendiente` for subsequent classification. The runner
reported `truncated: false` and `complete: true`.

The archive's oldest returned notice is dated 2024-06-12. Its year filter
offers 2011 onward, but the complete nine-page result contained no earlier
notices. The reader captures the entire public archive exposed by the board;
older notices, if they once existed, are not available in that public result.
The RSS is a short recent list, so it is used as a discovery link rather than
as a substitute for the paged lists.

The site's links to the general Boletín Oficial de Navarra and Portal de
Contratación de Navarra are useful cross-checks, but those are general feeds,
not dedicated Fustiñana notice-board archives; they are outside this municipal
capture. The municipal WordPress site has news and document pages, but no
separate notice-board archive was identified there.

## Planning feed

The Government of Navarra publishes the current municipal planning inventory
as a public shapefile. The Fustiñana row in
<https://idena.navarra.es/descargas/INFOTU_Pol_PlanUrbMun.zip> identifies a
vigente **Plan General Municipal**, links its SIUN instrument record at
<https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumento/18573>,
and links the final BON publication at
<https://www.navarra.es/home_es/Actualidad/BON/Boletines/2015/82/Anuncio-7/>.
Dataset documentation and its publisher are listed at
<https://datos.gob.es/es/catalogo/a15002917-inventario-de-planeamiento-urbanistico-municipal-vigente1>.
The adapter emits this verified plan record in the normal project output. It
does not invent a project geometry or plan publication date; the source's
2025-12-31 value is retained only as the inventory insertion date.

No public granted-licence register or execution schedule was verified, so
licences and schedule are disabled. Missing geometry jitter is disabled.
