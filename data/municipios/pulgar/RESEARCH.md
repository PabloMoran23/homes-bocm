# Pulgar: official publication sources

Research and live capture: 2026-12-06.

## Official sources checked

- Municipal publication archive: <https://www.ayuntamientopulgar.es/blog/>. The Ayuntamiento site labels it “Noticias” and it includes formal items such as EDICTO, a process-selection act, and publication of alternatives for a privately initiated urban action programme, alongside other municipal posts. The archive offers a linked “Página siguiente” control. Its public pages are captured without topic, category, or date filters.
- Ayuntamiento homepage: <https://www.ayuntamientopulgar.es/>. Search indexing exposes its recent-news listing and confirms those formal publication titles. A direct homepage request returned HTTP 403 during one probe; the archive URL itself was readable and completed in the live capture.
- Diputación de Toledo hosted e-office: <https://pulgar.toledo.gob.es/>. Its menu links to the news section at <https://pulgar.toledo.gob.es/noticias>. The current news listing returned zero results on 2026-12-06, and `/board/` returned a 404 page. No separate public notice board or municipal archive was found there. The e-office certificate was not trusted by the local default TLS store; the public page was still inspected read-only with certificate verification disabled. The news section does not provide another populated source for this capture.
- General BOP de Toledo: <https://bop.diputoledo.es/>. This is a provincial gazette, not a dedicated Pulgar board or issue archive, so it is outside this municipal capture. The Ayuntamiento homepage also links to the general procurement profile; it is a separate procurement service and is not included.

## Adapter and capture

`municipio.adapters.pulgar:PulgarAyuntamientoAdapter` reads the linked WordPress-style pagination of the municipal archive and deduplicates by canonical article URL. IDs are stable SHA-256-derived values prefixed `pulgar-web-`. It preserves article title, canonical URL, archive date, available excerpt, category name, and linked document attachments when present. It does not infer a publication date from article text or classify publication subject.

Live run: `municipio.anuncios_runner.update` with the manifest output directory pointed to the provided `evidence/` folder. Result was `status=ok`, 277 records, 69 pagination clicks (70 pages including the first), `truncated=false`, and `complete=true`. The pages were the archive root and the successive linked pages `/blog/page/2/` through `/blog/page/70/`; pagination followed each page's official next link until none remained. There were 277 explicit publication dates spanning 2018–2026, 277 source category labels, 256 excerpts, and no document attachment links on the archive cards. Per-article links are included for all 277 records. Original source categories include `noticias`, `eventos`, and `sin-categoria`; all were retained. All output records are marked pending classification by the shared pipeline.

## Coverage limits and planning

The captured source is the complete public municipal news archive exposed by the municipal site, not a separate e-office board; the e-office's current news view is empty and no board route was exposed. No blocked page occurred in the successful 70-page archive traversal. The general BOP and independent procurement service remain outside scope as described above. No reliable municipal planning inventory/feed with structured projects or spatial information was verified. The published urban-action notice remains among the captured notices, while `proyectos.enabled=false`; licencias and schedule are disabled and missing-coordinate jitter is false.

## Useful official links

- [Municipal archive](https://www.ayuntamientopulgar.es/blog/)
- [Municipal homepage](https://www.ayuntamientopulgar.es/)
- [Diputación-hosted municipal e-office](https://pulgar.toledo.gob.es/)
- [E-office news](https://pulgar.toledo.gob.es/noticias)
- [General Toledo provincial gazette](https://bop.diputoledo.es/)
