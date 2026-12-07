# Chozas de Abajo — research and capture coverage

Capture checked on 2026-12-06 using public, read-only HTTP access. The live notice
capture produced 25 deduplicated notices and completed without a failed page or
truncation. New records remain `clase: pendiente` for the shared classification
pipeline.

## Municipal notice sources

1. [Official Gestiona notice board](https://chozasdeabajo.sedelectronica.es/board/)
   - Shared reader: `municipio.gestiona_board.read_board`.
   - One list page visited; 6 notices, 0 “Mostrar más” calls, `truncated=false`.
   - Publication dates documented by the board range from 2026-07-10 through
     2026-12-02. Captured title, preview-document URL and UUID, expediente,
     procedure, original category, description, and publication date where shown.
     The current six records do not show an end date.
2. [Municipal website Tablón de Anuncios archive](https://www.chozasdeabajo.com/category/tablon-de-anuncios/)
   - Read through the public WordPress API at
     `https://www.chozasdeabajo.com/wp-json/wp/v2/categories?slug=tablon-de-anuncios`
     and paginated `.../posts?categories=57&per_page=100&page=1&_embed=1`.
   - One category lookup and one post-list page visited; 19 posts, API reports one
     page, `truncated=false`. Publication dates range from 2016-05-31 through
     2026-10-09. Captured post ID, title, permalink, published date, category,
     text description and linked attachments when present. No source procedure
     field is exposed for these posts; expediente is retained only when explicitly
     stated in the body.
3. [Legacy municipal Tablón link](https://www.aytochozasdeabajo.es/ayuntamiento/tablon-de-anuncios/)
   - Verified by public read: it redirects to the same Gestiona board above, so
     it is an official alias rather than a separate feed and adds no records.

The two captured notice lists were deduplicated by matching normalized title and
publication date. Total: 25 unique records (6 Gestiona, 19 archive). A non-urbanism
notice such as “XXI Feria de la Patata – Sábado 17 de octubre de 2026” is included.
No topic, category, or date filtering is applied. These sources were complete at
the time of capture; this does not assert that every notice historically published
or removed from the live board remains exposed. The general [Boletín Oficial de la
Provincia de León](https://bop.dipuleon.es/) is a useful complementary provincial
gazette, outside this municipal capture. The municipal [current
procurement](https://www.chozasdeabajo.com/notice-category/licitaciones-en-curso/)
and [finalized procurement](https://www.chozasdeabajo.com/notice-category/licitaciones-finalizadas/)
pages were also checked; both explicitly report “Actualmente no hay avisos
publicados” on the live page. They add no current records and do not indicate a
missing municipal notice-board page.

## Planning/project feed

The municipality publishes a separate [Urbanismo category
archive](https://www.chozasdeabajo.com/category/urbanismo/). Its public WordPress
category endpoint and post list were verified; one list page returned four named
municipal Urbanismo posts, dated from 2016-05-31 through 2026-05-18, with linked
documents. This is captured independently as ordinary project output rather than
being mixed into notices. The posts provide no linked project geometry and include
published notices as well as an energy installation communication, so records are
marked `publication_ready: false`; no coordinates or project phase are inferred.

## Live evidence and validation

- `evidence/anuncios.jsonl`: 25 public notices.
- `evidence/anuncios_state.json`: complete snapshot, no pagination calls, 25 rows.
- `evidence/proyectos.jsonl`: 4 current Urbanismo archive records.
- `python -m unittest municipio.test_chozas_de_abajo`: 2 tests passed. The fixture
  exercises a multi-page archive and a non-urbanism notice, plus missing-date
  behavior.

No partial source coverage or failed pages were observed in the live capture.
