# Maria de la Salut — INE 07035

## Official sources and scope

- Municipal homepage: https://www.ajmariadelasalut.net/ — links to the electronic
  office, the initial planning documentation section, and a separate
  contracting-information page.
- Official electronic office: https://mariadelasalut.sedelectronica.es/info.0
  — its public Tauler d'anuncis links to
  https://mariadelasalut.sedelectronica.es/board/.
- The board is Gestiona on the municipality's own `sedelectronica.es` host. The
  shared reader is configured for it and captures all rows without topic,
  category, or date filters. Its page source contains a single active-list view;
  no public archive, expired-notice control, or separate municipal mirror was
  exposed by the board page or municipal homepage during review.
- The general BOIB is a useful official gazette for notices that are legally
  published there, but no dedicated Maria de la Salut issue archive was found.
  It is not treated as this municipal-board feed. The municipal contracting
  information page (https://www.ajmariadelasalut.net/contractes/) is also useful
  context, but no separate procurement service is included in this capture.

## Live capture — 2026-12-06

The official board returned HTTP 200. The `anuncios_runner.update` live local
capture visited the board's first page and made 0 “Mostrar més” requests. It
returned 4 notices, `truncated: false`, `complete: true`; all are marked
`pendiente` for subsequent shared-pipeline classification. The raw page is
preserved at `evidence/board-source.html`; normalized output and state are in
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The rows expose the source document URL, title, expediente, original procedure,
original category, description, and publication date. All four showed category
“Anuncis”. Each source document page returned HTTP 200 and identifies its file
as an electronic PDF with a “Descarregar una còpia” action. The resulting
download URL is a generated session-style query link, so the stable document
page URL is retained in each record. Board and preview HTML are preserved under
`evidence/`; dates below are explicitly shown in the board:

| Date | Title | File / procedure | Source document |
| --- | --- | --- | --- |
| 2026-11-20 | Acta tribunal segona sessió - borsa policia local interí | 831/2026 · Seleccions de Personal i Provisions de Llocs de treball | https://mariadelasalut.sedelectronica.es/preview-document/30933d8b-2d35-4940-a7fb-29e387ffbae6 |
| 2026-11-19 | 035-MARIA DE LA SALUT | 122/2026 · Padró Municipal d'Habitants | https://mariadelasalut.sedelectronica.es/preview-document/44ee2ded-d0a4-4d71-846f-a8cb91d0da9c |
| 2026-10-22 | Publicació Bases Borsa de Treball per a Policia Local | 831/2026 · Seleccions de Personal i Provisions de Llocs de treball | https://mariadelasalut.sedelectronica.es/preview-document/6b9aaef8-f09b-415b-8c94-c3690724b878 |
| 2022-10-24 | Pla de Mesures Antifrau Maria de la Salut (Logos) | 135/2022 · Disposicions Normatives | https://mariadelasalut.sedelectronica.es/preview-document/06664be0-0b00-410e-a923-54ab1738c372 |

The active board page is complete according to the reader's pagination contract.
Historical expired announcements are a coverage gap because no public archive
was exposed. The capture does not claim coverage of the general BOIB or the
separate procurement channel; those are outside this municipal-board feed.

## Planning and licences

The municipal site links to “Documentació Inicial Planejament” at
https://www.ajmariadelasalut.net/documents-dinteres/#61-200-documentacio-inicial-planejament
and publishes initial planning documents, including a 2022 advance document.
The Consell de Mallorca reported delivering new planning documentation for
initial approval in November 2025 at
https://www.conselldemallorca.es/es/web/www/todas-las-noticias/-/asset_publisher/bqOupoVYvgPA/content/el-consell-de-mallorca-entrega-el-nuevo-planeamiento-urban%C3%ADstico-de-maria-de-la-salut-para-la-aprobaci%C3%B3n-inicial-despues-de-28-anos-sin-renovarse/695139.
These are static documents and a milestone report, not a maintained feed of
individual planning proceedings; `proyectos.enabled` is therefore false. No
public granted-licence register was verified, so `licencias.enabled` is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_maria_de_la_salut` passes 2 tests. Tests cover a
non-urbanism employment notice and two-page “Mostrar més” pagination using
deterministic injected responses.
