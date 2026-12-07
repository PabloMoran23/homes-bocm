# Artesa de Segre: municipal sources

## Notice sources

- The official electronic seat identifies its public **Tauler d'anuncis** at [artesadesegre.eadministracio.cat/board](https://artesadesegre.eadministracio.cat/board/). The municipal [transparency ordinance, article 23](https://www.artesadesegre.cat/ajuntament/reglaments-i-normatives/altres-ordenances-i-reglaments/ordenanca-municipal-num-40-reguladora-de-la-transparencia-i-administracio-electronica) says that this is the municipality's single official electronic board.
- The municipality maintains a dedicated [Anuncis list](https://www.artesadesegre.cat/ajuntament/anuncis) and a public [Anteriors archive](https://www.artesadesegre.cat/ajuntament/anuncis/anteriors). Both are municipal mirrors of notices, not the general BOP or a separate procurement service. The adapter returns their union with the active seat board.

The seat is a Gestiona-style board: its initial response has a `more_results` action and the next page is session-bound. The adapter calls the shared `municipio.gestiona_board.read_board` reader, then reads both municipal website lists. It does not filter by topic or publication date. Website cards retain their displayed title and all document links. Since these pages do not expose a publication date field, dates are left empty rather than inferred from filenames.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-05. The local artifacts are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

| Feed | Pages/documents visited | Notices |
|---|---:|---:|
| Electronic seat: first board page + one AJAX “show more” response | 2 | 13 |
| Municipal Anuncis listing | 1 | 17 |
| Municipal Anteriors archive | 1 | 41 |
| Deduplicated union | 4 requests total | 70 |

The result reports `status: ok`, one Gestiona click, `truncated: false`, and 70 rows. The single duplicate across the 71 source rows was merged, preserving both source URLs and available metadata. All 13 seat records expose publication date, expediente, category, procedure, description, document ID, and a document preview URL. The seat did not expose a separate attachment list or end date in these records. The website archive contributed document URLs and titles; it did not provide explicit dates. No source request failed, and each website index returned its notice cards without a next-page control.

The official site also has pages for [job opportunities](https://www.artesadesegre.cat/ajuntament/oferta-publica-docupacio) and [urban planning](https://www.artesadesegre.cat/ajuntament/informacio-urbanistica). The former provides process-specific material; the general electronic board remains the source for notices across subjects. The provincewide BOP and separate procurement profile are not additional municipal board feeds and are not represented as capture gaps.

## Planning feed

The municipality publishes its [POUM index](https://www.artesadesegre.cat/ajuntament/informacio-urbanistica/poum) and [POUM modifications index](https://www.artesadesegre.cat/ajuntament/informacio-urbanistica/poum/modificacions-poum), with links to the plan documents and modifications, including in-process items. The site also links the Generalitat's [RPUC search for INE 25034](http://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&tema=&comarcaSel=&municipiSel=25034&fromPage=load). This is a verified planning feed, so `proyectos.enabled` remains true. The normal project output records the municipal POUM and the modification documents; the pages do not provide linked project geometries, which remain unset. No publication or approval dates are inferred by the adapter.

No public register of granted municipal works/activity licences was verified. Licences and schedule remain disabled, and missing-coordinate jitter is disabled.
