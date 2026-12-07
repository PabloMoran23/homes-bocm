# Carboneras municipal source research

Research and live capture: 2026-12-07. Municipio INE `04032`, Almería,
Andalucía.

## Official notices included

1. **Current municipal notice board (Gestiona):**
   <https://carboneras.sedelectronica.es/board/>. The public listing is read by
   the shared `municipio.gestiona_board.read_board` reader. It is not limited by
   category or subject. The verified capture included plenary notices, equality
   plan surveys, employment selection/resolution notices, a delegation notice,
   an urban planning notice, and an archive-management listing.
2. **Diputación de Almería municipal mirror:**
   <https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/VporEntidadCategoria/?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Carboneras>.
   The official Red Provincial guidance says entity notices move to its
   historical board when their display term expires:
   <https://www.dipalme.org/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=5B4D5ACCE8847FA4C1256CEC002F04FB&p=dipalme>.
   The visible municipal view contained one plenary notice. The adapter follows
   Domino next-page links and opens each exposed notice detail.
3. **Official municipal historical mirror:**
   <https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/VporEntidadCategoria/?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Carboneras>.
   This request returned a human-verification challenge (“What code is in the
   image?”) rather than the archive. The adapter marks the combined result
   `truncated` so an inaccessible archive cannot be treated as an empty one.
   Public archive content is therefore a known coverage gap. No alternative
   official historical mirror was verified.

The general BOP de Almería and the independent State procurement platform are
not included: they are separate provincial/procurement services, not dedicated
Carboneras notice-board mirrors. The municipal board itself links those
services. Useful references: <https://app.dipalme.org/bop/> and
<https://contrataciondelestado.es/>.

## Planning and other feeds

No reliable public municipal inventory of planning projects was found. The
current and future planning announcements remain captured as notices in the
official board; no separate project feed is configured. The new Plan de
Ordenación Urbana is in a participation/preparation phase, but the reviewed
municipal pages did not expose a maintained project inventory. Municipal
licences and publication schedules are disabled because no public register or
feed was verified. Missing-coordinate jitter is disabled.

## Live capture evidence

The requested `municipio.anuncios_runner.update` run wrote
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json` using
`manifest._output_dir = evidence/`.

- Captured union: **8 notices** — 7 from Gestiona and 1 from the Diputación
  active mirror; stable IDs preserve each source identity.
- Gestiona list: **1 listing page, 0 pagination clicks**, no truncation on the
  current board listing. The live board returned explicit publication dates
  from 2025-02-10 through 2026-12-04 and source procedure values. Source
  categories are `Anuncios` on Gestiona and `Pleno` on the Diputación record.
- Diputación active mirror: **2 listing pages (including the followed Next
  view) and 1 detail page**, one record,
  published `2007-05-07`, category `Pleno`, procedure `Convocatoria de Sesión`,
  subcategory `Constitutiva`.
- Diputación archive: **1 request**, challenged by the human-verification page;
  no archive notice count can be confirmed.
- Combined runner status: `ok`, 8 rows, `truncated: true`,
  `anuncios_state.complete: false`. All rows remain pending classification.

Parser tests: `python -m unittest municipio.test_carboneras` passed (2 tests),
including an unrelated-to-urbanism notice and multi-page pagination.
