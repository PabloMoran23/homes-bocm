# Almoster source research

Capture checked on 2026-12-06 using public, read-only HTTP requests. All official sources below returned successfully. The announcement capture was run through `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`.

## Announcement feeds

1. **Official e-TAULER archive (AOC)** — [https://tauler.seu-e.cat/inici?idEns=4301150006](https://tauler.seu-e.cat/inici?idEns=4301150006). The municipality's official Seu-e certificates page identifies this as its electronic notice board: [https://seu-e.cat/es/web/almoster/estructura-i-certificats-digitals](https://seu-e.cat/es/web/almoster/estructura-i-certificats-digitals). Its public list API was read without subject, category, or date filters: `https://tauler.seu-e.cat/api/edictes?size=100&page=N&sort=dataPublicacioEfectiva%2Cdesc&ens=4301150006&locale=ca`.
   - Visited pages: 4 (page sizes 100, 100, 100, 54); API reported 354 records and 4 pages. Every row's public detail endpoint was read to collect official document-information links.
   - Captured: 354 notices. All 354 have title, publication date, category and description; 350 have a withdrawal/end date; 338 have a procedure/subcategory; 356 official attachment links were exposed. Publication dates range from 2017-06-06 through 2026-11-13 (ISO dates retained exactly as supplied).
2. **Municipal website notice archive** — [https://almoster.cat/taulell-anuncis/](https://almoster.cat/taulell-anuncis/). The page is an unpaginated archive arranged in accordion items and other document widgets. All document links and accordion entries were read, regardless of subject.
   - Visited pages: 1. Captured 66 records before deduplication; 2 exact-title overlaps with e-TAULER were merged, leaving 64 unique records from this source in the union.
   - The board page provides section/category and descriptive text for all 64 records, but no publication/end date fields. It exposes 18 file links. Fifteen records contain explicitly mentioned dates; these are normalized as `fechas_mencionadas` while remaining unassigned to publication/end date fields.

The live union contains **418 unique notices** and `anuncios_state.json` reports `complete: true`, `clicks: 3`, `rows: 418`. There were no failed pages, repeated pages, or page caps. Every notice is left `clase: pendiente` by the shared pipeline. Source-specific identity is retained in `fuente_origen`; the shared runner labels the adapter feed as `tablon_municipal` in `fuente`.

Evidence snapshots and outputs are in `evidence/`: `etauler_page_1.json` through `etauler_page_4.json`, `taulell_municipal.html`, `anuncios.jsonl`, and `anuncios_state.json`. The e-TAULER list response carries source title, description, publication/withdrawal dates, tags and original classifications. The detail response exposes attached document UUIDs; stable official `/api/documents/{uuid}/info` URLs are included instead of expiring object-store URLs.

## Planning feed and normal project output

The municipal [Urbanisme page](https://seu-e.cat/ca/web/almoster/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme) links to the Generalitat's [RPUC planning register filtered for Almoster (INE 43011)](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43011) and to the MUC viewer. The RPUC public search endpoint returned 23 registry results, of which 17 explicitly identify their municipality as Almoster. The adapter emits those 17 records separately as the normal project inventory; it does not mix them into notices. RPUC's `dataPublicacio` and `dataAprovacio` fields are blank for these entries; its generic `data` field is preserved as registry source evidence and is not relabeled as publication or approval date. No coordinates are provided, and project rows are marked `publication_ready: false` / `geometry_status: unavailable`.

The RPUC SPA is an official, municipality-linked planning register. Its API query and parsed project output are preserved as `evidence/rpuc_query.json` and `evidence/proyectos.jsonl`.

## Scope and limitations

- The general BOPT (Tarragona provincial gazette) and the separate Generalitat procurement platform are not municipal notice boards or dedicated Almoster issue archives, so they are not included. The municipal page itself links documents published in other venues where they are also exposed locally.
- The municipal website board page is a static archive with no visible pagination or page cap. The e-TAULER archive exposes `amagarHistoric: false`; all 354 rows returned by its public list API were captured.
- Metadata is source-limited: the municipal archive has no structured dates, and four e-TAULER records omit withdrawal dates while 16 omit a procedure/subcategory. These omissions reflect the public source fields, not inaccessible pages.
- The portal separately links to a contract profile, but that independent procurement service is outside announcement-board scope.
